"""Verify a built image using new containers and a new, retained test volume."""
import argparse
import json
import subprocess
import time
from uuid import uuid4


def docker(*args, data=None):
    result = subprocess.run(["docker", *args], input=data, text=True,
                            capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"Docker {args[0]} failed with exit {result.returncode}")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="Locally built SYNAPTIC-AI image tag")
    args = parser.parse_args()
    volume = "synaptic-validation-" + uuid4().hex
    owned = []
    docker("volume", "create", volume)
    print("Retained test volume:", volume, flush=True)

    def launch(command):
        container = docker("run", "-d", "--rm", "--network", "none",
                           "--mount", f"type=volume,source={volume},target=/data",
                           "-e", "SYNAPTIC_DB=/data/test.sqlite3", args.image, *command)
        owned.append(container)
        return container

    def inside(container, code):
        return docker("exec", "-i", container, "python", "-B", "-", data=code)

    def request(container, path, payload=None):
        code = "import urllib.request,json\n"
        if payload is None:
            code += f"r=urllib.request.urlopen('http://127.0.0.1:8000'+{path!r},timeout=10)\n"
        else:
            body = json.dumps(payload).encode()
            code += ("r=urllib.request.urlopen(urllib.request.Request("
                     f"'http://127.0.0.1:8000'+{path!r},data={body!r},"
                     "headers={'Content-Type':'application/json'}),timeout=10)\n")
        code += "print(json.dumps(r.read().decode() if " + repr(path) + "=='/' else json.load(r)))"
        return json.loads(inside(container, code))

    api_command = ["python", "-m", "uvicorn", "synaptic.main:app",
                   "--host", "127.0.0.1", "--port", "8000"]

    def wait_api(container):
        for _ in range(80):
            try:
                return request(container, "/api/health")
            except (RuntimeError, ValueError):
                time.sleep(1)
        raise RuntimeError("API startup timed out")

    try:
        api = launch(api_command)
        worker = launch(["python", "-m", "synaptic.worker", "--poll", "0.2"])
        assert wait_api(api)["mode"] == "simulation"
        assert "<html" in request(api, "/").lower()
        key = "validation-" + uuid4().hex
        job = request(api, "/api/jobs", {"idempotency_key": key, "proposal": {
            "request_id": key, "text": "Summarize the local research draft",
            "action": "publish_summary"}})
        states = [job["status"]]
        for _ in range(100):
            job = request(api, "/api/jobs/" + job["id"])
            if job["status"] != states[-1]:
                states.append(job["status"])
            if job["status"] in ("completed", "failed"):
                break
            time.sleep(0.3)
        assert job["status"] == "completed", job["status"]
        run = request(api, "/api/runs/" + job["run_id"])
        events = request(api, "/api/runs/" + job["run_id"] + "/events")
        assert len(run["result"]["messages"]) == 6 and events
        query = """import sqlite3,json
d=sqlite3.connect('file:/data/test.sqlite3?mode=ro',uri=True)
print(json.dumps([d.execute('SELECT count(*) FROM runs').fetchone()[0],
 d.execute("SELECT count(*) FROM evaluation_jobs WHERE status='completed'").fetchone()[0],
 d.execute('SELECT count(*) FROM audit_events').fetchone()[0]]))
"""
        a = json.loads(inside(api, query))
        w = json.loads(inside(worker, query))
        assert a == w and a[0] == 1 and a[1] == 1
        docker("stop", api)
        owned.remove(api)
        api = launch(api_command)
        wait_api(api)
        assert request(api, "/api/runs/" + job["run_id"])["id"] == job["run_id"]
        print("PASS", "states", states, "stages", len(run["result"]["messages"]),
              "events", len(events), "shared SQLite counts", a,
              "persistence after API recreation", flush=True)
    finally:
        for container in owned:
            docker("stop", container)


if __name__ == "__main__":
    main()
