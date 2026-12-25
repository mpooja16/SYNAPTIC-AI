"""Check the compiled dashboard and API in a single local process."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from container_smoke import check

ROOT = Path(__file__).resolve().parents[1]


def main():
    if not (ROOT / "frontend/dist/index.html").exists():
        raise SystemExit("Build the frontend first")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "SYNAPTIC_DB": str(Path(tmp) / "production.sqlite3")}
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "synaptic.main:app",
                                   "--host", "127.0.0.1", "--port", str(port)],
                                  cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL)
        worker = None
        try:
            for _ in range(150):
                try:
                    with urlopen(base + "/api/health", timeout=1) as response:
                        assert json.load(response)["status"] == "ok"
                    break
                except OSError:
                    if server.poll() is not None:
                        raise RuntimeError("Server exited")
                    time.sleep(.2)
            else:
                raise RuntimeError("Startup timed out")
            with urlopen(base + "/") as response:
                html = response.read().decode()
            assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
            assert assets, "Compiled assets missing"
            for asset in assets:
                with urlopen(base + asset) as response:
                    assert response.status == 200 and response.read()
            worker = subprocess.Popen([sys.executable, "-m", "synaptic.worker", "--poll", "0.2"],
                                      cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL)
            check(base)
            print("Compiled dashboard, assets, API and worker passed.")
        finally:
            if worker is not None:
                worker.terminate()
                worker.wait(timeout=15)
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    main()
