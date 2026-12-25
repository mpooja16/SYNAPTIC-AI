import pytest

from synaptic.causal_estimation import estimate


def test_standardization_removes_confounding():
    rows = ([{"z": "low", "a": 0, "y": 0}] * 9 +
            [{"z": "low", "a": 1, "y": 0}] +
            [{"z": "high", "a": 0, "y": 1}] +
            [{"z": "high", "a": 1, "y": 1}] * 9)
    result = estimate(rows, "a", "y", ["z"], repeats=100)
    assert result["standardized_risk_difference"] == pytest.approx(0)
    assert result["conditional_bootstrap_95"] == [0, 0]
    assert result == estimate(rows, "a", "y", ["z"], repeats=100)


def test_overlap_and_missing_values():
    with pytest.raises(ValueError, match="Overlap"):
        estimate([{"a": 1, "y": 0, "z": "x"}], "a", "y", ["z"])
    with pytest.raises(ValueError, match="Missing"):
        estimate([{"a": 1, "y": 0}], "a", "y", ["z"])
    with pytest.raises(ValueError, match="binary"):
        estimate([{"a": 2, "y": 0, "z": "x"}], "a", "y", ["z"])
