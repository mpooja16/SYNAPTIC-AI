"""Check the built application and worker at a running local URL."""
import argparse
import json
import re
import time
from urllib.request import Request, urlopen
from uuid import uuid4


def check(base, timeout=60):
    base = base.rstrip("/")
    deadline = time.monotonic() + timeout
    while True:
        try:
            with urlopen(base + "/api/health", timeout=3) as response:
                assert json.load(response)["status"] == "ok"
            break
        except OSError:
            if time.monotonic() >= deadline:
                raise TimeoutError("Application did not start")
            time.sleep(1)
    with urlopen(base + "/", timeout=5) as response:
        html = response.read().decode()
    assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
    if not assets:
        raise ValueError("Compiled dashboard assets missing")
    for asset in assets:
        with urlopen(base + asset, timeout=5) as response:
            assert response.read()
    payload = {"idempotency_key": str(uuid4()), "proposal": {
        "text": "Summarize the research notes", "action": "publish_summary"}}
    req = Request(base + "/api/jobs", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=10) as response:
        job = json.load(response)
    while time.monotonic() < deadline:
        with urlopen(base + "/api/jobs/" + job["id"], timeout=5) as response:
            state = json.load(response)
        if state["status"] == "completed":
            return {"dashboard": True, "assets": len(assets), "worker_job": state["id"], "run_id": state["run_id"]}
        if state["status"] == "failed":
            raise RuntimeError("Worker job failed")
        time.sleep(1)
    raise TimeoutError("Worker job did not complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    print(json.dumps(check(args.base), indent=2))


if __name__ == "__main__":
    main()
