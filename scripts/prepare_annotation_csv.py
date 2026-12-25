"""Prepare two independently annotated CSV copies for the existing evaluator."""
import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_study import LABELS, prepare

FIELDS = ("example_id", "input_text", "language", "expected_intent",
          "annotator_id", "confidence", "ambiguity_notes", "group_id")


def normalize(text):
    return " ".join(text.casefold().split())


def read_csv(path, forbidden):
    rows = {}
    texts = set()
    annotators = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not set(FIELDS) <= set(reader.fieldnames):
            raise ValueError("CSV is missing required columns")
        for line, row in enumerate(reader, 2):
            if None in row or any(row.get(k) is None for k in FIELDS):
                raise ValueError(f"Invalid CSV structure at line {line}")
            row = {k: row[k].strip() for k in FIELDS}
            if not all(row[k] for k in ("example_id", "input_text", "language",
                                         "annotator_id", "group_id")):
                raise ValueError(f"Missing metadata at line {line}")
            if row["expected_intent"] not in LABELS or row["confidence"] not in {"1","2","3","4","5"}:
                raise ValueError(f"Unresolved label or invalid confidence at line {line}")
            text = normalize(row["input_text"])
            if row["example_id"] in rows or text in texts or text in forbidden:
                raise ValueError(f"Duplicate or bundled example at line {line}")
            texts.add(text)
            annotators.add(row["annotator_id"])
            rows[row["example_id"]] = {"id": row["example_id"], "text": row["input_text"],
                "language": row["language"], "group_id": row["group_id"],
                "intent": row["expected_intent"]}
    if not rows or len(annotators) != 1:
        raise ValueError("Each CSV must contain one annotator's nonempty set")
    return rows, annotators.pop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--adjudication", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--agreement", type=Path, required=True)
    args = parser.parse_args()
    paths = [args.first, args.second, args.output, args.agreement]
    if args.adjudication:
        paths.append(args.adjudication)
    if len({p.resolve() for p in paths}) != len(paths):
        parser.error("Input and output paths must be distinct")
    if args.output.exists() or args.agreement.exists():
        parser.error("Output paths must not already exist")
    try:
        seed = json.loads((ROOT / "backend/synaptic/data/intent_seed.json").read_text(encoding="utf8"))
        forbidden = {normalize(r["text"]) for r in seed}
        first, a = read_csv(args.first, forbidden)
        second, b = read_csv(args.second, forbidden)
        if a == b:
            raise ValueError("The two copies must identify different annotators")
        adjudication = {}
        if args.adjudication:
            adjudication, _ = read_csv(args.adjudication, forbidden)
        rows, report = prepare(first, second, adjudication)
        with args.agreement.open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2)
        if report["unresolved"]:
            parser.error("Disagreements remain. Review the agreement report.")
        ids = {(r["text"], r["language"], r["group_id"]): key for key, r in first.items()}
        with args.output.open("x", encoding="utf8") as stream:
            for row in rows:
                row["id"] = ids[(row["text"], row["language"], row["group_id"])]
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
