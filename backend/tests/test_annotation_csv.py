import csv

import pytest

from scripts.prepare_annotation_csv import FIELDS, read_csv
from scripts.prepare_study import prepare


def write_fixture(path, annotator, label="summarize"):
    # Synthetic unit-test data only, never research annotations.
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow({"example_id": "fixture-1", "input_text": "Unit test fixture",
                         "language": "en", "expected_intent": label,
                         "annotator_id": annotator, "confidence": "5",
                         "ambiguity_notes": "", "group_id": "fixture-group"})


def test_csv_preparation_and_agreement(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    write_fixture(a, "fixture-a")
    write_fixture(b, "fixture-b", "archive")
    first, _ = read_csv(a, set())
    second, _ = read_csv(b, set())
    rows, report = prepare(first, second)
    assert not rows and report["unresolved"] == 1
    rows, report = prepare(first, second, first)
    assert len(rows) == 1 and report["unresolved"] == 0


def test_csv_rejects_unresolved_and_bundled_text(tmp_path):
    path = tmp_path / "fixture.csv"
    write_fixture(path, "fixture-a", "")
    with pytest.raises(ValueError, match="Unresolved"):
        read_csv(path, set())
    write_fixture(path, "fixture-a")
    with pytest.raises(ValueError, match="bundled"):
        read_csv(path, {"unit test fixture"})
