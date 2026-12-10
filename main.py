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
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVICES = ROOT / "services"
FRONTEND = ROOT / "frontend"
VENV = SERVICES / ".venv"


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


def wait_for(url: str, timeout: float = 60.0) -> bool:
    """Poll a URL until it answers with HTTP 2xx.

    Args:
        url: Address to poll.
        timeout: Seconds to wait before giving up.

    Returns:
        True when the URL answered in time.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if 200 <= response.status < 300:
                    return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(0.5)
    return False


def start_api(port: int) -> subprocess.Popen:
    """Start the mock backend with uvicorn.

    Args:
        port: TCP port for the API.

    Returns:
        The running uvicorn process.
    """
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
    )


def start_app(port: int, api_url: str | None) -> subprocess.Popen:
    """Start the Next.js dev server.

    Args:
        port: TCP port for the app.
        api_url: Mock backend base URL, or None for fixture mode.

    Returns:
        The running dev server process.
    """
    env = os.environ.copy()
    if api_url:
        env["NEXT_PUBLIC_API_BASE_URL"] = api_url
    else:
        env.pop("NEXT_PUBLIC_API_BASE_URL", None)
    return subprocess.Popen(
        [npm(), "run", "dev", "--", "--port", str(port)], cwd=FRONTEND, env=env
    )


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
    args = parser.parse_args()

    with_api, with_app = not args.no_api, not args.api_only
    if not args.skip_install:
        install(with_api, with_app)

    processes: list[subprocess.Popen] = []
    api_url = f"http://localhost:{args.api_port}" if with_api else None
    try:
        if with_api:
            processes.append(start_api(args.api_port))
            if not wait_for(f"{api_url}/health"):
                print("✗ A API não respondeu em /health.", file=sys.stderr)
                return 1
            print(f"✓ API simulada: {api_url}  (docs: {api_url}/docs)")
        if with_app:
            processes.append(start_app(args.app_port, api_url))
            app_url = f"http://localhost:{args.app_port}"
            if wait_for(app_url, timeout=120):
                source = "API simulada" if api_url else "fixtures do contrato"
                print(f"✓ App do entregador: {app_url}  (dados: {source})")
        print("Ctrl+C para encerrar.")
        while all(process.poll() is None for process in processes):
            time.sleep(1)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        stop(processes)


if __name__ == "__main__":
    sys.exit(main())
