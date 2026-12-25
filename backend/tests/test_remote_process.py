import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import Request, urlopen


def test_remote_worker_over_http(tmp_path):
    backend = Path(__file__).resolve().parents[1]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {**os.environ, "SYNAPTIC_DB": str(tmp_path / "remote.sqlite3"), "SYNAPTIC_REMOTE_WORKERS": "1"}
    base = f"http://127.0.0.1:{port}"
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "synaptic.main:app", "--host",
                                "127.0.0.1", "--port", str(port)], cwd=backend, env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(150):
            try:
                with urlopen(base + "/api/health", timeout=1):
                    break
            except OSError:
                assert process.poll() is None
                time.sleep(.2)
        else:
            raise AssertionError("Coordinator did not start")
        payload = {"idempotency_key": "process-test", "proposal": {
            "text": "Summarize the research report", "action": "publish_summary"}}
        request = Request(base + "/api/jobs", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=10) as response:
            job = json.load(response)
        subprocess.run([sys.executable, "-m", "synaptic.remote_worker", "--coordinator", base, "--once"],
                       cwd=backend, env=env, check=True, timeout=60)
        with urlopen(base + "/api/jobs/" + job["id"], timeout=10) as response:
            result = json.load(response)
        assert result["status"] == "completed"
        assert result["run_id"]
        worker = subprocess.Popen([sys.executable, "-m", "synaptic.remote_worker", "--coordinator",
                                   base, "--poll", "0.2"], cwd=backend, env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            script = backend.parent / "scripts/remote_acceptance.py"
            output = subprocess.check_output([sys.executable, str(script), "--coordinator", base,
                                              "--timeout", "30"], timeout=45)
            assert json.loads(output)["remote_result"] is True
        finally:
            worker.terminate()
            worker.wait(timeout=15)
    finally:
        process.terminate()
        process.wait(timeout=15)
