import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from evaluate_external import load_rows, accuracy_interval, evaluate_rows


def test_external_dataset_rejects_duplicates(tmp_path):
    path = tmp_path / "study.jsonl"
    row = {"text": "Independent example alpha", "intent": "summarize", "language": "en", "group_id": "a"}
    path.write_text(json.dumps(row) + "\n" + json.dumps(row), encoding="utf8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_rows(path)


def test_bootstrap_requires_multiple_groups():
    assert accuracy_interval([{"group_id": "a"}], [True]) is None
    rows = [{"group_id": "a"}, {"group_id": "b"}]
    assert accuracy_interval(rows, [True, False], repeats=100) == [0, 1]


def test_external_report_omits_text():
    rows = [{"text": "Write a brief overview of these results", "intent": "summarize", "language": "en", "group_id": "a"},
            {"text": "Set aside additional processing capacity", "intent": "allocate", "language": "en", "group_id": "b"}]
    report = evaluate_rows(rows)
    assert report["overall"]["count"] == 2
    assert report["overall"]["group_count"] == 2
    assert rows[0]["text"] not in json.dumps(report)
