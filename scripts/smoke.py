"""Exercise the local API and Vite proxy with a temporary database."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

def request(url, data=None):
    payload = None if data is None else json.dumps(data).encode()
    req = Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return response.read()

def wait_for(url, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Server exited during startup")
        try:
            return request(url)
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("Server startup timed out")

def main():
    backend_port, frontend_port = free_port(), free_port()
    while frontend_port == backend_port:
        frontend_port = free_port()
    with tempfile.TemporaryDirectory(dir=ROOT / "frontend" / "node_modules", prefix=".smoke-") as tmp:
        env = {**os.environ, "SYNAPTIC_DB": str(Path(tmp) / "smoke.sqlite3"),
               "SYNAPTIC_API_TARGET": f"http://127.0.0.1:{backend_port}",
               "SYNAPTIC_VITE_CACHE": str(Path(tmp) / "vite-cache")}
        processes = []
        try:
            backend = subprocess.Popen([sys.executable, "-m", "uvicorn", "synaptic.main:app",
                                        "--host", "127.0.0.1", "--port", str(backend_port)],
                                       cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL)
            processes.append(backend)
            wait_for(f"http://127.0.0.1:{backend_port}/api/health", backend)
            frontend = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                                         "--port", str(frontend_port), "--strictPort"],
                                        cwd=ROOT / "frontend", env=env, stdout=subprocess.DEVNULL)
            processes.append(frontend)
            base = f"http://127.0.0.1:{frontend_port}"
            assert b"SYNAPTIC-AI" in wait_for(base, frontend)
            assert b"ResearchPanels" in request(base + "/src/main.tsx")
            assert json.loads(request(base + "/api/health"))["mode"] == "simulation"
            request(base + "/api/resources", {"id":"research report","content":"First finding. Second finding."})
            run = json.loads(request(base + "/api/runs", {
                "text": "Publish a concise research summary", "action": "publish_summary", "target_resource": "research report",
                "edges": [{"source": "publish_summary", "target": "loss", "probability": 0.8}],
                "outcomes": [{"node": "loss", "impact": 0.5}]}))
            assert run["status"] == "pending"
            reviewed = json.loads(request(base + "/api/runs/" + run["id"] + "/review", {
                "verdict": "approve", "reviewer": "Smoke test", "reason": "Reviewed simulation"}))
            assert reviewed["status"] == "approved"
            execution = json.loads(request(base + "/api/runs/" + run["id"] + "/execute", {}))
            assert execution["status"] == "verified"
            backend.terminate()
            backend.wait(timeout=10)
            restarted = subprocess.Popen([sys.executable, "-m", "uvicorn", "synaptic.main:app",
                                          "--host", "127.0.0.1", "--port", str(backend_port)],
                                         cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL)
            processes.append(restarted)
            wait_for(f"http://127.0.0.1:{backend_port}/api/health", restarted)
            assert json.loads(request(base + "/api/runs/" + run["id"] + "/execution")) == execution
            assert len(json.loads(request(base + "/api/runs/" + run["id"] + "/events"))) == 3
            print("Live proxy, evaluation, review, execution and restart persistence passed.")
        finally:
            for process in reversed(processes):
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

if __name__ == "__main__":
    main()
