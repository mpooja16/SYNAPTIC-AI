from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from synaptic import jobs, store
from synaptic.main import app
from synaptic.worker import process_one


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "jobs.sqlite3")
    with store.connection():
        pass


def submission(key="one", text="Summarize the research notes"):
    return jobs.Submission(idempotency_key=key, proposal={"text": text, "action": "publish_summary"})


def test_idempotency_and_worker_persistence():
    first = jobs.submit(submission())
    assert jobs.submit(submission())["id"] == first["id"]
    with pytest.raises(ValueError):
        jobs.submit(submission(text="Archive the research notes"))
    assert process_one()
    finished = jobs.get(first["id"])
    assert finished["status"] == "completed"
    assert store.get(finished["run_id"]) is not None
    assert not process_one()


def test_claim_is_exclusive_and_expired_token_is_fenced():
    jobs.submit(submission())
    with ThreadPoolExecutor(max_workers=4) as pool:
        claims = list(pool.map(lambda _: jobs.claim(stamp=100), range(4)))
    assert sum(c is not None for c in claims) == 1
    old = next(c for c in claims if c)
    new = jobs.claim(stamp=100 + jobs.LEASE_SECONDS)
    assert new["token"] != old["token"]
    assert not jobs.renew(old["id"], old["token"], stamp=101)
    assert not jobs.complete(old, {}, stamp=101 + jobs.LEASE_SECONDS)
    assert not jobs.fail(old, "late", stamp=101 + jobs.LEASE_SECONDS)


def test_retry_limit_and_expiry():
    id = jobs.submit(submission())["id"]
    for stamp in (100, 200, 300):
        job = jobs.claim(stamp)
        assert job
    assert jobs.claim(400) is None
    assert jobs.get(id)["status"] == "failed"
    assert jobs.get(id)["attempts"] == 3


def test_api_conflict_and_missing():
    with TestClient(app) as client:
        payload = submission().model_dump(mode="json")
        response = client.post("/api/jobs", json=payload)
        assert response.status_code == 202
        assert client.get("/api/jobs/" + response.json()["id"]).status_code == 200
        payload["proposal"]["text"] = "Different proposal"
        assert client.post("/api/jobs", json=payload).status_code == 409
        assert client.get("/api/jobs/missing").status_code == 404


def test_operations_and_retry():
    id = jobs.submit(submission())["id"]
    jobs.touch_worker("worker-one")
    job = jobs.claim()
    assert jobs.fail(job, "TemporaryFailure")
    assert jobs.get(id)["status"] == "queued"
    stats = jobs.operations()
    assert stats["recent_workers"] == 1
    assert stats["jobs_by_status"]["queued"] == 1
    assert process_one()
    assert jobs.get(id)["attempts"] == 2
