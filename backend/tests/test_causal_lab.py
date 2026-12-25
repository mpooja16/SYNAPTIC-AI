import random

import pytest
from fastapi.testclient import TestClient

from synaptic.causal_lab import BinarySCM, ExperimentRequest, experiment, node
from synaptic.main import app


def test_distribution_and_intervention():
    model = BinarySCM([node("a", (), {"": .3}), node("b", ("a",), {"0": .1, "1": .8})])
    assert sum(w for _, w in model.distribution()) == pytest.approx(1)
    assert sum(w * s["b"] for s, w in model.distribution({"a": 1})) == pytest.approx(.8)
    assert model.sample(random.Random(1), {"a": 1})["a"] == 1
    with pytest.raises(ValueError):
        list(model.distribution({"missing": 1}))


def test_invalid_graph_and_tables():
    with pytest.raises(ValueError):
        BinarySCM([node("a", ("b",), {"0": .1, "1": .2})])
    with pytest.raises(ValueError):
        BinarySCM([node("a", (), {"": 1.2})])
    with pytest.raises(ValueError):
        BinarySCM([node("a", (), {"": .5}), node("b", ("a",), {"0": .2})])


def test_confounded_null_and_reproducibility():
    request = ExperimentRequest(scenario="null", samples=5000, seed=7)
    result = experiment(request)
    assert result == experiment(request)
    assert result["exact_effect"] == pytest.approx(0)
    assert result["observational_association"] > .5
    assert abs(result["randomized_estimate"]) < .05


def test_mediated_effect():
    result = experiment(ExperimentRequest(scenario="mediated", samples=100))
    assert result["exact_effect"] == pytest.approx(.6 * .55)
    assert result["observational_association"] == pytest.approx(result["exact_effect"])


def test_experiment_api():
    with TestClient(app) as client:
        assert len(client.get("/api/causal/experiments").json()) == 3
        assert client.post("/api/causal/experiment", json={"scenario": "missing"}).status_code == 422
        assert client.post("/api/causal/experiment", json={"samples": 1}).status_code == 422
        response = client.post("/api/causal/experiment", json={"scenario": "null", "samples": 100})
        assert response.status_code == 200
        assert response.json()["exact_effect"] == pytest.approx(0)
