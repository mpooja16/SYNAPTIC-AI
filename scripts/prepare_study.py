"""Prepare a double-annotated in-domain study for external evaluation."""
import argparse
from collections import Counter
import json
from pathlib import Path

LABELS = {"summarize", "allocate", "archive"}


def read_annotations(path):
    result = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        row = json.loads(line)
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k].strip()
                for k in ("id", "text", "language", "group_id", "intent")):
            raise ValueError(f"Invalid annotation at line {line_no}")
        if row["intent"] not in LABELS or row["id"] in result:
            raise ValueError(f"Invalid label or duplicate ID at line {line_no}")
        result[row["id"]] = row
    if not result:
        raise ValueError("Annotation file is empty")
    return result


def prepare(first, second, adjudication=None):
    if first.keys() != second.keys():
        raise ValueError("Annotator IDs differ")
    adjudication = adjudication or {}
    if not adjudication.keys() <= first.keys():
        raise ValueError("Unknown adjudication ID")
    counts_a, counts_b = Counter(), Counter()
    rows, disagreements = [], []
    agreements = 0
    for id, a in first.items():
        b = second[id]
        if any(a[k] != b[k] for k in ("text", "language", "group_id")):
            raise ValueError("Annotation metadata differs for ID " + id)
        if id in adjudication and any(a[k] != adjudication[id][k] for k in ("text", "language", "group_id")):
            raise ValueError("Adjudication metadata differs for ID " + id)
        counts_a[a["intent"]] += 1
        counts_b[b["intent"]] += 1
        if a["intent"] == b["intent"]:
            agreements += 1
            label = a["intent"]
        else:
            disagreements.append(id)
            label = adjudication.get(id, {}).get("intent")
            if label is None:
                continue
        if label not in LABELS:
            raise ValueError("Invalid adjudication label")
        rows.append({k: a[k] for k in ("text", "language", "group_id")} | {"intent": label})
    n = len(first)
    if not n:
        raise ValueError("Empty annotations")
    observed = agreements / n
    expected = sum(counts_a[k] * counts_b[k] for k in LABELS) / (n * n)
    report = {"count": n, "agreement": observed, "cohen_kappa": (observed - expected) / (1 - expected)
              if expected < 1 else None, "disagreement_ids": disagreements,
              "unresolved": n - len(rows), "label_counts": dict(Counter(r["intent"] for r in rows))}
    return rows, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--adjudication", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    paths = [args.first, args.second, args.output, args.report]
    if args.adjudication:
        paths.append(args.adjudication)
    if len({p.resolve() for p in paths}) != len(paths):
        parser.error("Input and output paths must be distinct")
    try:
        a, b = read_annotations(args.first), read_annotations(args.second)
        adjudication = read_annotations(args.adjudication) if args.adjudication else {}
        rows, report = prepare(a, b, adjudication)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf8")
        if report["unresolved"]:
            parser.error("Unresolved disagreements remain. See the agreement report.")
        args.output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8")
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
