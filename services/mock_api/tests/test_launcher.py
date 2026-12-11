"""Launcher lifecycle checks using isolated local processes and sockets."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from unittest.mock import Mock

import pytest

import main as launcher

ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = ROOT / "src" / "output"


def test_app_receives_allocated_tunnel_host(monkeypatch):
    """Pass the actual public hostname and backend origin to Next.js.

    Args:
        monkeypatch: Fixture replacing the frontend subprocess.
    """
    spawn = Mock()
    monkeypatch.setattr(launcher, "npm", lambda: "npm")
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)

    launcher.start_app(
        3100,
        "http://127.0.0.1:8100",
        proxy_api=True,
        public_url="https://lastmile-test.trycloudflare.com",
    )

    env = spawn.call_args.kwargs["env"]
    assert env["LASTMILE_TUNNEL_HOST"] == "lastmile-test.trycloudflare.com"
    assert env["NEXT_PUBLIC_API_BASE_URL"] == "/api"
    assert env["LASTMILE_DEMO_API_ORIGIN"] == "http://127.0.0.1:8100"


@pytest.mark.parametrize("recovers", [True, False])
def test_quick_tunnel_retries_provisioning_429(monkeypatch, recovers):
    """Keep only the successful tunnel process and bound provisioning retries.

    Args:
        monkeypatch: Fixture replacing subprocesses and network checks.
        recovers: Whether Cloudflare accepts the third attempt.
    """
    url = "https://lastmile-test.trycloudflare.com"
    refusal = "ERR failed with status 429: [10000] Tunnelstore request failed\n"
    attempts = [
        Mock(stdout=io.StringIO(line))
        for line in [refusal, refusal, f"| {url} |\n" if recovers else refusal]
    ]
    spawn = Mock(side_effect=attempts)
    delay = Mock()
    stop = Mock()
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    monkeypatch.setattr(launcher.time, "sleep", delay)
    monkeypatch.setattr(launcher, "stop", stop)

    processes = []
    assert launcher._start_quick_tunnel("cloudflared", 3100, processes) == (
        url if recovers else None
    )
    assert [call.args[0] for call in delay.call_args_list] == [5, 15]
    assert [call.args[0] for call in stop.call_args_list] == [
        [attempt] for attempt in (attempts[:2] if recovers else attempts)
    ]
    assert processes == (attempts[2:] if recovers else [])


def test_api_port_conflict_is_reported_without_stopping_listener(
    tmp_path: Path,
) -> None:
    """Keep an unrelated listener alive when the API bind fails.

    Args:
        tmp_path: Isolated backend data directory for the launcher process.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing_sessions = {path.name for path in OUTPUT_DIR.iterdir() if path.is_dir()}
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        environment = os.environ.copy()
        environment["LASTMILE_DATA_DIR"] = str(tmp_path / "data")

        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "main.py"),
                "--api-only",
                "--skip-install",
                "--api-port",
                str(port),
            ],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=20,
        )

        assert result.returncode == 1
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            pass

    new_sessions = [
        path
        for path in OUTPUT_DIR.iterdir()
        if path.is_dir() and path.name not in existing_sessions
    ]
    events = [
        json.loads(line)
        for session in new_sessions
        for line in (session / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert any(
        event.get("event") == "session.failed"
        and event.get("outcome") == "api_not_ready"
        for event in events
    )
