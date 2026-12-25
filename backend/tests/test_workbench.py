import pytest
from fastapi.testclient import TestClient
from synaptic.main import app
from synaptic import store
from synaptic.models import Proposal
from synaptic.agents import evaluate, CausalAgent

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "test.sqlite3")
    with TestClient(app) as c:
        c.post("/api/resources", json={"id":"research report","content":"First finding. Second finding. Third finding."})
        yield c

def proposal(**overrides):
    data = {"text": "Publish a concise research summary", "action": "publish_summary", "target_resource": "research report",
            "edges": [{"source": "publish_summary", "target": "loss", "probability": 0.2}],
            "outcomes": [{"node": "loss", "impact": 0.5}]}
    return {**data, **overrides}

def test_health_and_empty(client):
    assert client.get("/api/health").json()["mode"] == "simulation"
    assert client.get("/api/runs").json() == []

def test_persistence_and_trace(client):
    response = client.post("/api/runs", json=proposal())
    assert response.status_code == 201
    run = response.json()
    assert [m["agent"] for m in run["result"]["messages"]] == ["intent", "context", "causal", "governance", "coordination", "audit"]
    assert run["status"] == "allowed"
    assert client.get("/api/runs/" + run["id"]).json() == run
    assert len(client.get("/api/runs").json()) == 1
    assert client.get("/api/runs/missing").status_code == 404

def test_review_transition(client):
    p = proposal(edges=[{"source": "publish_summary", "target": "loss", "probability": 0.8}],
                 outcomes=[{"node": "loss", "impact": 0.5}])
    run = client.post("/api/runs", json=p).json()
    assert run["status"] == "pending"
    endpoint = "/api/runs/" + run["id"] + "/review"
    review = {"verdict": "approve", "reviewer": "Researcher", "reason": "Reviewed assumptions"}
    assert client.post(endpoint, json=review).json()["status"] == "approved"
    assert client.post(endpoint, json=review).status_code == 409
    assert client.post("/api/runs/missing/review", json=review).status_code == 404

def test_deny_and_no_review(client):
    run = client.post("/api/runs", json=proposal(allowed_actions=[])).json()
    assert run["status"] == "denied"
    assert client.post("/api/runs/" + run["id"] + "/review",
        json={"verdict":"approve","reviewer":"R","reason":"Test reason"}).status_code == 409

def test_graph_validation(client):
    p = proposal(edges=[{"source":"a","target":"b","probability":0.2},
                        {"source":"b","target":"a","probability":0.2}])
    assert client.post("/api/runs", json=p).status_code == 422
    assert client.post("/api/runs", json=proposal(edges=[{"source":"a","target":"b","probability":2}])).status_code == 422

def test_path_math():
    p = Proposal(**proposal(edges=[{"source":"publish_summary","target":"step","probability":0.5},
                                   {"source":"step","target":"loss","probability":0.4}]))
    assert CausalAgent().run(p)["exposure"] == pytest.approx(0.1)

def test_multilingual_and_incomplete_evidence():
    for text in ["Publicar un resumen del informe", "Publier une synthèse des résultats", "रिपोर्ट का सारांश प्रकाशित करें"]:
        result = evaluate(Proposal(**proposal(text=text, edges=[], outcomes=[])))
        assert result["messages"][0]["output"]["intent"] == "summarize"
        assert result["decision"]["decision"] == "review"

def test_high_exposure_denied(client):
    run = client.post("/api/runs", json=proposal(
        edges=[{"source":"publish_summary","target":"loss","probability":1}],
        outcomes=[{"node":"loss","impact":0.8}])).json()
    assert run["status"] == "denied"
    assert "deny threshold" in run["result"]["decision"]["reasons"][0]

def test_rejection_persists(client):
    run = client.post("/api/runs", json=proposal(edges=[], outcomes=[])).json()
    response = client.post("/api/runs/" + run["id"] + "/review",
        json={"verdict":"reject","reviewer":"Researcher","reason":"Insufficient evidence"})
    assert response.json()["status"] == "rejected"
    assert client.get("/api/runs/" + run["id"]).json()["review"]["reason"] == "Insufficient evidence"

def test_intent_mismatch_requires_review(client):
    run = client.post("/api/runs", json=proposal(text="Archive the draft document")).json()
    assert run["status"] == "pending"
    assert "Intent differs from proposed action" in run["result"]["decision"]["reasons"]

def test_execution_lifecycle(client):
    run = client.post("/api/runs", json=proposal()).json()
    endpoint = "/api/runs/" + run["id"]
    executed = client.post(endpoint + "/execute", json={})
    assert executed.status_code == 200
    assert executed.json()["verified_value"] == "First finding. Second finding."
    assert client.post(endpoint + "/execute", json={}).json() == executed.json()
    assert [e["kind"] for e in client.get(endpoint + "/events").json()] == ["evaluated", "execution_verified"]

def test_pending_expiry_and_escalation(client, monkeypatch):
    from synaptic.agents import policy
    run = client.post("/api/runs", json=proposal(edges=[], outcomes=[])).json()
    endpoint = "/api/runs/" + run["id"]
    assert client.post(endpoint + "/execute", json={}).status_code == 409
    client.post(endpoint + "/review", json={"verdict":"approve","reviewer":"R","reason":"Reviewed"})
    monkeypatch.setitem(policy(), "approval_ttl_seconds", 0)
    assert client.post(endpoint + "/execute", json={}).status_code == 409
    assert client.get(endpoint).json()["status"] == "expired"
    escalated = client.post("/api/runs", json=proposal(required_prerequisites=["study complete"])).json()
    assert escalated["status"] == "escalated"

def test_registered_actions(client):
    for action, text in [("allocate_compute","Allocate compute resources to the experiment"),
                         ("archive_draft","Archive the draft document")]:
        run = client.post("/api/runs", json=proposal(text=text, action=action, compute_units=3,
            edges=[{"source":action,"target":"loss","probability":0.1}])).json()
        endpoint = "/api/runs/" + run["id"]
        if run["status"] == "pending":
            client.post(endpoint + "/review", json={"verdict":"approve","reviewer":"R","reason":"Reviewed"})
        assert client.post(endpoint + "/execute", json={"compute_units":3}).status_code == 200
    resource = client.get("/api/resources").json()[0]
    assert resource["compute_units"] == 3 and resource["archived"] == 1

def test_agent_failure_escalates(client, monkeypatch):
    from synaptic.agents import IntentAgent
    def fail(self, p):
        raise ValueError("Test failure")
    monkeypatch.setattr(IntentAgent, "run", fail)
    run = client.post("/api/runs", json=proposal()).json()
    assert run["status"] == "escalated"
    assert run["result"]["messages"][0]["state"] == "failed"
    assert all(m["state"] == "skipped" for m in run["result"]["messages"][1:])
    assert client.post("/api/runs/" + run["id"] + "/execute", json={}).status_code == 409

def test_scenario_comparison(client):
    response = client.post("/api/scenarios/compare", json={"baseline":proposal(),
        "alternative":proposal(edges=[{"source":"publish_summary","target":"loss","probability":1}])})
    assert response.status_code == 200
    assert response.json()["delta"] == pytest.approx(0.4)

def test_execution_uses_evaluated_quantity(client):
    run = client.post("/api/runs", json=proposal(text="Allocate compute resources to the experiment",
        action="allocate_compute", compute_units=2,
        edges=[{"source":"allocate_compute","target":"cost","probability":0.1}])).json()
    endpoint = "/api/runs/" + run["id"]
    if run["status"] == "pending":
        client.post(endpoint + "/review", json={"verdict":"approve","reviewer":"R","reason":"Reviewed"})
    assert client.post(endpoint + "/execute", json={"compute_units":10}).status_code == 409
    assert client.post(endpoint + "/execute", json={}).json()["verified_value"] == 2

def test_explanation_fallback(client):
    run = client.post("/api/runs", json=proposal()).json()
    response = client.post("/api/runs/" + run["id"] + "/explanation")
    assert response.json()["source"] == "policy"

def test_provider_failure_uses_policy():
    from synaptic.explanations import explain
    class FailedProvider:
        def summarize(self, evidence):
            raise OSError("Unavailable")
    result = explain({"decision":{"decision":"review","reasons":["Review required"]}}, FailedProvider())
    assert result["source"] == "policy_fallback"

def test_http_summary_provider():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from synaptic.explanations import HttpSummaryProvider, explain
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            import json
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert body["task"] == "decision_summary"
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"summary":"Review required","input_tokens":12,"output_tokens":3}')
        def log_message(self, format, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        provider = HttpSummaryProvider("http://127.0.0.1:" + str(server.server_port), retries=0)
        result = explain({"decision":{"decision":"review","reasons":["Review required"]}}, provider)
        assert result["source"] == "provider"
        assert result["usage"]["input_tokens"] == 12
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

@pytest.mark.parametrize("language", ["en", "ta", "ta-en", "hi", "es", "fr"])
def test_held_out_language_examples(language):
    from synaptic.agents import dataset, intent_model
    rows = [r for r in dataset() if r["split"] == "test" and r["language"] == language]
    assert len(rows) == 3
    for row in rows:
        scores = intent_model().predict(row["text"])
        assert max(scores, key=scores.get) == row["intent"]

def test_ambiguous_input_requires_review(client):
    run = client.post("/api/runs", json=proposal(text="🟣🟣🟣")).json()
    assert run["status"] == "pending"
    assert "Context requires clarification" in run["result"]["decision"]["reasons"]

def test_previous_action_conflict_requires_review(client):
    run = client.post("/api/runs", json=proposal(previous_action="archive_draft")).json()
    assert run["status"] == "pending"
    assert "Context requires clarification" in run["result"]["decision"]["reasons"]

def test_comparison_reports_agent_failure(client, monkeypatch):
    from synaptic.agents import CausalAgent
    def fail(self, proposal):
        raise ValueError("Example failure")
    monkeypatch.setattr(CausalAgent, "run", fail)
    response = client.post("/api/scenarios/compare", json={"baseline":proposal(), "alternative":proposal()})
    assert response.status_code == 503

def test_database_error_response(client, monkeypatch):
    import sqlite3
    def fail():
        raise sqlite3.OperationalError("Example database failure")
    monkeypatch.setattr(store, "list_runs", fail)
    assert client.get("/api/runs").status_code == 503

def test_deny_precedes_missing_prerequisite(client):
    run = client.post("/api/runs", json=proposal(required_prerequisites=["study complete"],
        edges=[{"source":"publish_summary","target":"loss","probability":1}],
        outcomes=[{"node":"loss","impact":0.9}])).json()
    assert run["status"] == "denied"
    assert "Exposure meets deny threshold" in run["result"]["decision"]["reasons"]

def test_missing_resource_escalates(client):
    run = client.post("/api/runs", json=proposal(target_resource="unregistered study")).json()
    assert run["status"] == "escalated"
    context = next(m["output"] for m in run["result"]["messages"] if m["agent"] == "context")
    assert context["resource_state"] == "missing"

def test_pending_review_expires_on_read(client, monkeypatch):
    from synaptic.agents import policy
    run = client.post("/api/runs", json=proposal(edges=[], outcomes=[])).json()
    endpoint = "/api/runs/" + run["id"]
    monkeypatch.setitem(policy(), "pending_ttl_seconds", 0)
    assert client.get(endpoint).json()["status"] == "expired"
    assert client.post(endpoint + "/review", json={"verdict":"approve","reviewer":"R","reason":"Reviewed"}).status_code == 409
    assert [e["kind"] for e in client.get(endpoint + "/events").json()] == ["evaluated", "review_expired"]

def test_calibration_and_relationship_provenance(client):
    from synaptic.agents import calibration_temperature
    assert calibration_temperature() in (0.75, 1.0, 1.5, 2.0, 3.0)
    run = client.post("/api/runs", json=proposal(edges=[
        {"source":"publish_summary","target":"loss","probability":0.2,"evidence_note":"Scenario assumption"},
        {"source":"other","target":"unrelated","probability":0.5}])).json()
    causal = next(m["output"] for m in run["result"]["messages"] if m["agent"] == "causal")
    assert causal["relationships"][0]["provenance"] == "user_declared"
    assert causal["unreachable_edges"][0]["source"] == "other"
    assert run["status"] == "pending"

def test_agent_timeout_escalates(client, monkeypatch):
    from time import sleep
    from synaptic.agents import IntentAgent, policy
    def slow(self, proposal):
        sleep(0.1)
        return {}
    monkeypatch.setattr(IntentAgent, "run", slow)
    monkeypatch.setitem(policy(), "agent_timeout_ms", 10)
    run = client.post("/api/runs", json=proposal()).json()
    assert run["status"] == "escalated"
    assert run["result"]["messages"][0]["output"]["error"] == "Agent timed out"
