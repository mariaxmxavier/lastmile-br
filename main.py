"""Start the LastMile BR demo: the mock backend API and the courier frontend.

Usage:
    python main.py                 # install if needed, start API (:8000) + app (:3000)
    python main.py --api-only      # only the mock backend
    python main.py --no-api        # only the app, using contract fixtures
    python main.py --skip-install  # do not create the venv or run npm install

The API resets its SQLite and TinyDB stores to the 5-record seeds on every
start. Press Ctrl+C to stop everything.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
SERVICES = ROOT / "services"
FRONTEND = ROOT / "frontend"
VENV = SERVICES / ".venv"
sys.path.insert(0, str(SERVICES / "mock_api" / "src"))

from mock_api.session_logging import SessionWriter

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def venv_python() -> Path:
    """Return the backend virtual environment's Python executable.

    Returns:
        Path to ``python`` inside ``services/.venv``.
    """
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def npm() -> str:
    """Return the npm executable for this platform.

    Returns:
        The npm command path.

    Raises:
        SystemExit: npm is not installed.
    """
    found = shutil.which("npm.cmd" if os.name == "nt" else "npm") or shutil.which("npm")
    if not found:
        raise SystemExit("npm não encontrado: instale o Node.js 20+.")
    return found


def install(with_api: bool, with_app: bool) -> None:
    """Create the venv and install dependencies when they are missing.

    Args:
        with_api: Prepare the Python backend.
        with_app: Prepare the Next.js frontend.
    """
    if with_api and not venv_python().exists():
        print("» Criando services/.venv e instalando dependências do backend…")
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
        subprocess.run(
            [
                str(venv_python()),
                "-m",
                "pip",
                "install",
                "-q",
                "-r",
                str(SERVICES / "requirements.txt"),
            ],
            check=True,
        )
    if with_app and not (FRONTEND / "node_modules").exists():
        print("» Instalando dependências do frontend (npm ci)…")
        subprocess.run([npm(), "ci"], cwd=FRONTEND, check=True)


def wait_for(
    url: str, timeout: float = 60.0, process: subprocess.Popen | None = None
) -> bool:
    """Poll a URL until it answers with HTTP 2xx.

    Args:
        url: Address to poll.
        timeout: Seconds to wait before giving up.
        process: Optional child process whose early exit cancels the wait.

    Returns:
        True when the URL answered in time.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if 200 <= response.status < 300:
                    return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(0.5)
    return False


def start_api(port: int, app_port: int) -> subprocess.Popen:
    """Start the mock backend with uvicorn.

    Args:
        port: TCP port for the API.
        app_port: TCP port selected for the frontend origin.

    Returns:
        The running uvicorn process.
    """
    env = os.environ.copy()
    env["LASTMILE_FRONTEND_ORIGIN"] = f"http://localhost:{app_port}"
    env["LASTMILE_DEMO"] = "1"
    return subprocess.Popen(
        [
            str(venv_python()),
            "-m",
            "uvicorn",
            "mock_api.app:app",
            "--app-dir",
            str(SERVICES / "mock_api" / "src"),
            "--port",
            str(port),
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )


def start_app(
    port: int,
    api_url: str | None,
    *,
    proxy_api: bool = False,
    public_url: str | None = None,
) -> subprocess.Popen:
    """Start the Next.js dev server.

    Args:
        port: TCP port for the app.
        api_url: Mock backend base URL, or None for fixture mode.
        proxy_api: Route browser API requests through the frontend origin.
        public_url: Allocated tunnel URL whose hostname Next.js should allow.

    Returns:
        The running dev server process.
    """
    env = os.environ.copy()
    env.pop("LASTMILE_TUNNEL_HOST", None)
    if public_url:
        env["LASTMILE_TUNNEL_HOST"] = public_url.removeprefix("https://")
    if api_url:
        env["NEXT_PUBLIC_API_BASE_URL"] = "/api" if proxy_api else api_url
        if proxy_api:
            env["LASTMILE_DEMO_API_ORIGIN"] = api_url
    else:
        env.pop("NEXT_PUBLIC_API_BASE_URL", None)
    return subprocess.Popen(
        [npm(), "run", "dev", "--", "--port", str(port)], cwd=FRONTEND, env=env
    )


def _cloudflared_executable() -> str | None:
    executable = shutil.which("cloudflared")
    if executable or os.name != "nt":
        return executable
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        directory = os.environ.get(variable)
        if directory:
            candidate = Path(directory) / "cloudflared" / "cloudflared.exe"
            if candidate.is_file():
                return str(candidate)
    return None


def _start_quick_tunnel(
    executable: str, port: int, processes: list[subprocess.Popen]
) -> str | None:
    for attempt, delay in enumerate((5, 15, None), start=1):
        process = subprocess.Popen(
            [
                executable,
                "tunnel",
                "--no-autoupdate",
                "--protocol",
                "http2",
                "--url",
                f"http://127.0.0.1:{port}",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        processes.append(process)
        events: queue.Queue[tuple[str, str]] = queue.Queue()

        def read_output(stream, output):
            """Relay errors and signal provisioning results to the launcher.

            Args:
                stream: Cloudflared's combined output stream.
                output: Queue consumed by the provisioning loop.
            """
            with stream:
                for line in stream:
                    match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                    if match:
                        output.put(("url", match.group()))
                    elif "status 429" in line.lower():
                        output.put(("limited", line.strip()))
                    if " ERR " in line:
                        print(line, end="", file=sys.stderr)
            output.put(("exit", ""))

        threading.Thread(
            target=read_output, args=(process.stdout, events), daemon=True
        ).start()
        try:
            kind, value = events.get(timeout=40)
        except queue.Empty:
            kind, value = "timeout", ""
        if kind == "url":
            return value
        stop([process])
        processes.remove(process)
        if kind != "limited":
            print("✗ O túnel Cloudflare não ficou pronto.", file=sys.stderr)
            return None
        print(f"✗ Cloudflare recusou o túnel ({attempt}/3): {value}", file=sys.stderr)
        if delay is not None:
            time.sleep(delay)
    return None


def stop(processes: list[subprocess.Popen]) -> None:
    """Stop the processes this script started, including their children.

    Args:
        processes: Processes started by this script.
    """
    for process in processes:
        if process.poll() is not None:
            continue
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
            )
        else:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> int:
    """Parse arguments, start the requested parts, and wait for Ctrl+C.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description="Inicia o demo LastMile BR.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--api-only", action="store_true", help="só o backend")
    mode.add_argument("--no-api", action="store_true", help="só o app (fixtures)")
    parser.add_argument("--skip-install", action="store_true")
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--app-port", type=int, default=3000)
    parser.add_argument("--quick-tunnel", action="store_true")
    args = parser.parse_args()
    if args.quick_tunnel and args.api_only:
        parser.error("--quick-tunnel requer o app")

    with_api, with_app = not args.no_api, not args.api_only
    session_id = uuid4().hex
    session_dir = ROOT / "src" / "output" / session_id
    writer = SessionWriter(session_dir)
    writer.write_event(
        {
            "event": "session.started",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    )
    processes: list[subprocess.Popen] = []
    output_threads: list[threading.Thread] = []
    api_host = "127.0.0.1" if args.quick_tunnel else "localhost"
    api_url = f"http://{api_host}:{args.api_port}" if with_api else None

    def relay_api_output(process: subprocess.Popen) -> None:
        """Forward ordinary API output and persist structured records.

        Args:
            process: API child whose stdout is being consumed.
        """
        if process.stdout is None:
            return
        for line in process.stdout:
            if line.startswith("LASTMILE_SESSION_EVENT "):
                try:
                    event = json.loads(line.removeprefix("LASTMILE_SESSION_EVENT "))
                    if event.get("event") == "request.completed":
                        writer.write_request(event)
                    else:
                        writer.write_event(event)
                except (ValueError, TypeError, OSError):
                    writer.write_event(
                        {"event": "api.event_rejected", "outcome": "invalid"}
                    )
                continue
            print(line, end="")

    try:
        if args.quick_tunnel:
            try:
                with socket.create_connection(("localhost", args.app_port), timeout=1):
                    print(
                        f"✗ Porta do app já em uso: {args.app_port}.", file=sys.stderr
                    )
                    return 1
            except OSError:
                pass
        if not args.skip_install:
            install(with_api, with_app)
        if with_api:
            api_process = start_api(args.api_port, args.app_port)
            processes.append(api_process)
            relay = threading.Thread(
                target=relay_api_output, args=(api_process,), daemon=True
            )
            relay.start()
            output_threads.append(relay)
            if not wait_for(f"{api_url}/health", process=api_process):
                print("✗ A API não respondeu em /health.", file=sys.stderr)
                writer.write_event(
                    {"event": "session.failed", "outcome": "api_not_ready"}
                )
                return 1
            print(f"✓ API simulada: {api_url}  (docs: {api_url}/docs)")
        public_url = None
        tunnel_process = None
        if args.quick_tunnel:
            executable = _cloudflared_executable()
            if executable:
                public_url = _start_quick_tunnel(executable, args.app_port, processes)
                if public_url:
                    tunnel_process = processes[-1]
            else:
                print("✗ Instale cloudflared para iniciar o túnel.", file=sys.stderr)
        if with_app:
            processes.append(
                start_app(
                    args.app_port,
                    api_url,
                    proxy_api=args.quick_tunnel,
                    public_url=public_url,
                )
            )
            app_url = f"http://localhost:{args.app_port}"
            if wait_for(app_url, timeout=120, process=processes[-1]):
                source = "API simulada" if api_url else "fixtures do contrato"
                print(f"✓ App do entregador: {app_url}  (dados: {source})")
            else:
                print("✗ O app não respondeu durante a inicialização.", file=sys.stderr)
                writer.write_event(
                    {"event": "session.failed", "outcome": "app_not_ready"}
                )
                return 1
        if args.quick_tunnel:
            if public_url and wait_for(public_url, timeout=60, process=tunnel_process):
                print(f"✓ App público: {public_url}", flush=True)
            else:
                if tunnel_process is not None:
                    stop([tunnel_process])
                    processes.remove(tunnel_process)
                print(f"» App disponível localmente: {app_url}", file=sys.stderr)
                writer.write_event({"event": "tunnel.failed", "outcome": "unavailable"})
        writer.write_event({"event": "session.ready", "outcome": "success"})
        print("Ctrl+C para encerrar.")
        while processes and all(process.poll() is None for process in processes):
            time.sleep(1)
        writer.write_event({"event": "session.failed", "outcome": "child_exited"})
        return 1
    except KeyboardInterrupt:
        writer.write_event({"event": "session.exited", "outcome": "interrupted"})
        return 0
    except Exception as error:
        # The message may contain a path or other local detail; retain only its type.
        writer.write_event({"event": "session.failed", "outcome": type(error).__name__})
        print(f"✗ Falha ao iniciar o demo ({type(error).__name__}).", file=sys.stderr)
        return 1
    finally:
        stop(processes)
        for thread in output_threads:
            thread.join(timeout=2)
        writer.write_event({"event": "session.exited", "outcome": "stopped"})


if __name__ == "__main__":
    sys.exit(main())
