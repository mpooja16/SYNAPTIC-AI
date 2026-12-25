import pytest
from fastapi.testclient import TestClient

from synaptic import store
from synaptic.main import app
from synaptic.studies import StudyRequest, calculate


def config():
    return {"hypothesis": "Review changes delay", "treatment": "review", "outcome": "delay",
            "samples": 100, "seed": 12, "nodes": [
                {"name": "review", "parents": [], "probabilities": {"": .5}},
                {"name": "delay", "parents": ["review"], "probabilities": {"0": .1, "1": .4}}]}


def test_study_persistence_and_export(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "study.sqlite3")
    with TestClient(app) as client:
        created = client.post("/api/causal/studies", json=config())
        assert created.status_code == 201
        entry = created.json()
        assert entry["result"]["exact_difference"] == pytest.approx(.3)
        assert client.get("/api/causal/studies/" + entry["id"]).json() == entry
        export = client.get("/api/causal/studies/" + entry["id"] + "/export")
        assert "attachment" in export.headers["content-disposition"]
        assert client.get("/api/causal/studies").json()[0]["id"] == entry["id"]
        assert client.get("/api/causal/studies/missing").status_code == 404
    with TestClient(app) as client:
        assert client.get("/api/causal/studies").json()[0] == entry


def test_study_validation_and_repeatability():
    request = StudyRequest.model_validate(config())
    assert calculate(request) == calculate(request)
    invalid = config()
    invalid["nodes"][0]["parents"] = ["delay"]
    with pytest.raises(ValueError):
        StudyRequest.model_validate(invalid)
    invalid = config()
    invalid["treatment"] = "delay"
    with pytest.raises(ValueError):
        StudyRequest.model_validate(invalid)
