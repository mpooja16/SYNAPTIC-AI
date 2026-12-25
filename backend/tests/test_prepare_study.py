import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from prepare_study import prepare


def test_annotation_agreement_and_adjudication():
    a = {"1": {"text": "Summarize notes", "language": "en", "group_id": "g1", "intent": "summarize"},
         "2": {"text": "Reserve capacity", "language": "en", "group_id": "g2", "intent": "allocate"}}
    b = {k: dict(v) for k, v in a.items()}
    b["2"]["intent"] = "archive"
    rows, report = prepare(a, b)
    assert len(rows) == 1 and report["unresolved"] == 1
    assert report["agreement"] == .5
    rows, report = prepare(a, b, {"2": a["2"]})
    assert len(rows) == 2 and report["unresolved"] == 0
    with pytest.raises(ValueError, match="IDs differ"):
        prepare(a, {})
