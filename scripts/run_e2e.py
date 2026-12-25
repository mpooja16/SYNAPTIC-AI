"""Run Chrome browser tests against isolated local servers."""
import os
import argparse
from contextlib import contextmanager
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
FRONTEND = ROOT / "frontend"

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

def require_available_port(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"Local test port {port} is already in use") from exc

def wait_for(url, process):
    for _ in range(150):
        if process.poll() is not None:
            raise RuntimeError("A test server exited during startup")
        try:
            with urlopen(url, timeout=2):
                if process.poll() is None:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("Test server startup timed out")

@contextmanager
def services(backend_port, frontend_port):
    require_available_port(backend_port)
    require_available_port(frontend_port)
    with tempfile.TemporaryDirectory(dir=FRONTEND / "node_modules", prefix=".e2e-", ignore_cleanup_errors=True) as tmp:
        base = f"http://127.0.0.1:{frontend_port}"
        env = {**os.environ, "SYNAPTIC_DB": str(Path(tmp) / "e2e.sqlite3"),
               "SYNAPTIC_API_TARGET": f"http://127.0.0.1:{backend_port}",
               "SYNAPTIC_VITE_CACHE": str(Path(tmp) / "vite-cache"),
               "SYNAPTIC_E2E_URL": base, "SYNAPTIC_E2E_ARTIFACTS": str(Path(tmp) / "test-results"), "SYNAPTIC_SUMMARY_URL": ""}
        processes = []
        try:
            python = str(PYTHON) if PYTHON.exists() else sys.executable
            backend = subprocess.Popen([python, "-m", "uvicorn", "synaptic.main:app",
                "--host", "127.0.0.1", "--port", str(backend_port)], cwd=ROOT / "backend", env=env)
            processes.append(backend)
            wait_for(f"http://127.0.0.1:{backend_port}/api/health", backend)
            worker = subprocess.Popen([python, "-m", "synaptic.worker", "--poll", "0.2"],
                                      cwd=ROOT / "backend", env=env)
            processes.append(worker)
            frontend = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                "--port", str(frontend_port), "--strictPort"], cwd=FRONTEND, env=env)
            processes.append(frontend)
            # This also verifies that Vite's /api proxy reaches FastAPI.
            wait_for(base + "/api/health", frontend)
            if worker.poll() is not None:
                raise RuntimeError("The test worker exited during startup")
            yield base, env
        finally:
            for p in reversed(processes):
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="Serve fixed ports for direct Playwright runs")
    parser.add_argument("--control-dir", type=Path, help="Supervisor control directory")
    args, playwright_args = parser.parse_known_args()
    if args.serve:
        if playwright_args:
            parser.error("Unexpected arguments in server mode")
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
        try:
            with services(8000, 5173):
                if args.control_dir:
                    (args.control_dir / "ready").touch()
                while not args.control_dir or not (args.control_dir / "stop").exists():
                    time.sleep(1)
        except KeyboardInterrupt:
            return 0
        finally:
            if args.control_dir:
                (args.control_dir / "stopped").touch()
        return 0
    backend_port, frontend_port = free_port(), free_port()
    while backend_port == frontend_port:
        frontend_port = free_port()
    with services(backend_port, frontend_port) as (_, env):
        return subprocess.call(["node", "node_modules/@playwright/test/cli.js", "test",
                                "--config", "playwright.config.mjs", *playwright_args], cwd=FRONTEND, env=env)

if __name__ == "__main__":
    raise SystemExit(main())
