"""Check a running research coordinator and remote worker end to end."""
import argparse
import json
import time
from urllib.request import Request, urlopen
from uuid import uuid4


def request(base, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(base.rstrip("/") + path, data=data,
                  headers={"Content-Type": "application/json"} if data else {})
    with urlopen(req, timeout=15) as response:
        return json.load(response)


def check(base, timeout):
    job = request(base, "/api/jobs", {"idempotency_key": str(uuid4()), "proposal": {
        "text": "Summarize the research notes", "action": "publish_summary"}})
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = request(base, "/api/jobs/" + job["id"])
        if state["status"] == "failed":
            raise RuntimeError("Job failed")
        if state["status"] == "completed":
            events = request(base, "/api/runs/" + state["run_id"] + "/events")
            if not any(e["kind"] == "worker_result" and e["detail"].get("origin") == "remote_research"
                       for e in events):
                raise RuntimeError("A local worker completed the job; remote execution was not verified")
            return {"job_id": job["id"], "run_id": state["run_id"], "remote_result": True}
        time.sleep(1)
    raise TimeoutError("Remote worker did not complete within the deadline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinator", required=True)
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("Timeout must be positive")
    try:
        print(json.dumps(check(args.coordinator, args.timeout), indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
