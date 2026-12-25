from fastapi.testclient import TestClient
import pytest

from synaptic import store, benchmarks, jobs
from synaptic.main import app


def test_dataset_registry_evaluation_and_export(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "bench.sqlite3")
    dataset = {"name": "Pilot", "version": "1", "provenance": "Synthetic test fixture",
               "examples": [{"text": "Prepare a concise account of these findings", "intent": "summarize",
                             "language": "en", "group_id": "group1", "split": "test"}]}
    with TestClient(app) as client:
        asset = client.post("/api/research/datasets", json=dataset)
        assert asset.status_code == 201
        run = client.post("/api/research/assets/" + asset.json()["id"] + "/run")
        assert run.status_code == 201
        report = run.json()["report"]
        assert report["overall"]["calibrated_char_word"]["count"] == 1
        assert "word_only" in report["overall"]
        assert client.get("/api/research/runs/" + run.json()["id"] + "/export").status_code == 200
        assert client.get("/api/research/runs").json()[0]["id"] == run.json()["id"]
        dataset["examples"].append({**dataset["examples"][0], "split": "train"})
        assert client.post("/api/research/datasets", json=dataset).status_code == 422


def test_scenario_benchmark_and_operations(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "scenario.sqlite3")
    with TestClient(app) as client:
        asset = client.post("/api/research/scenarios", json={"name": "Local",
            "cases": [{"name": "Missing resource", "expected": "escalate", "proposal": {
                "text": "Summarize the research report", "action": "publish_summary"}}]}).json()
        run = client.post("/api/research/assets/" + asset["id"] + "/run").json()
        assert run["report"]["decision_accuracy"] == 1
        response = client.post("/api/runs", json={"text": "Summarize the research report", "action": "publish_summary"})
        assert response.status_code == 201
        stats = jobs.operations()
        assert stats["queue_depth"] == 0
        assert stats["agents"]["intent"]["count"] == 1


def test_dataset_rejects_group_leakage():
    with pytest.raises(ValueError, match="group"):
        benchmarks.Dataset.model_validate({"name": "x", "version": "1", "provenance": "test", "examples": [
            {"text": "Prepare an overview of the findings", "intent": "summarize", "language": "en", "group_id": "a", "split": "test"},
            {"text": "Reserve additional capacity", "intent": "allocate", "language": "en", "group_id": "a", "split": "train"}]})
