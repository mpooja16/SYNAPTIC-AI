import pytest
from fastapi.testclient import TestClient

from synaptic import jobs, store
from synaptic.agents import IntentAgent, CausalAgent
from synaptic.main import app
from synaptic.models import Proposal


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "remote.sqlite3")
    monkeypatch.setenv("SYNAPTIC_REMOTE_WORKERS", "1")
    with TestClient(app) as client:
        yield client


def test_remote_stages_are_coordinated_and_persisted(client):
    proposal = Proposal(text="Summarize the research report", action="publish_summary")
    job = jobs.submit(jobs.Submission(idempotency_key="remote-test", proposal=proposal))
    lease = client.post("/api/remote/claim").json()
    assert lease["id"] == job["id"]
    payload = {"token": lease["token"], "intent": IntentAgent().run(proposal),
               "causal": CausalAgent().run(proposal), "intent_ms": 1, "causal_ms": 1}
    assert client.post(f"/api/remote/{job['id']}/renew", json={"token": lease["token"]}).status_code == 200
    assert client.post(f"/api/remote/{job['id']}/complete", json=payload).status_code == 200
    result = store.get(jobs.get(job["id"])["run_id"])
    assert result["status"] != "allowed"
    assert [m["agent"] for m in result["result"]["messages"]] == [
        "intent", "context", "causal", "governance", "coordination", "audit"]
    assert client.post(f"/api/remote/{job['id']}/complete", json=payload).status_code == 409


def test_remote_disabled_and_invalid_evidence(client, monkeypatch):
    monkeypatch.setenv("SYNAPTIC_REMOTE_WORKERS", "0")
    assert client.post("/api/remote/claim").status_code == 404
    monkeypatch.setenv("SYNAPTIC_REMOTE_WORKERS", "1")
    jobs.submit(jobs.Submission(idempotency_key="invalid", proposal={
        "text": "Summarize the report", "action": "publish_summary"}))
    lease = client.post("/api/remote/claim").json()
    response = client.post(f"/api/remote/{lease['id']}/complete", json={
        "token": lease["token"], "intent": {}, "causal": {}, "intent_ms": 1, "causal_ms": 1})
    assert response.status_code == 422
