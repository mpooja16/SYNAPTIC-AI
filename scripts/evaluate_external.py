"""Evaluate the frozen local classifier on an independently supplied JSONL file."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.agents import dataset, intent_model, temperature_scale, calibration_temperature, identify_language
from evaluate import LABELS, metrics, calibration_metrics


def normalize(text):
    return " ".join(text.casefold().split())


def load_rows(path):
    rows = []
    forbidden = {normalize(r["text"]) for r in dataset()}
    seen = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        try:
            row = json.loads(line)
            if not all(isinstance(row.get(k), str) and row[k].strip()
                       for k in ("text", "intent", "language", "group_id")):
                raise ValueError("text, intent, language and group_id are required")
            if row["intent"] not in LABELS:
                raise ValueError("Unknown intent label")
            key = normalize(row["text"])
            if key in forbidden or key in seen:
                raise ValueError("Duplicate or bundled example")
            seen.add(key)
            rows.append(row)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError(f"Invalid row {line_no}: {exc}") from exc
    if not rows:
        raise ValueError("Dataset is empty")
    return rows


def accuracy_interval(rows, correct, repeats=1000, seed=42):
    groups = defaultdict(list)
    for row, hit in zip(rows, correct):
        groups[row["group_id"]].append(int(hit))
    values = list(groups.values())
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    estimates = []
    for _ in range(repeats):
        sampled = [rng.choice(values) for _ in values]
        estimates.append(sum(map(sum, sampled)) / sum(map(len, sampled)))
    estimates.sort()
    return [estimates[int(.025 * (repeats - 1))], estimates[int(.975 * (repeats - 1))]]


def evaluate_rows(rows):
    model = intent_model()
    temperature = calibration_temperature()
    def scores(text):
        return temperature_scale(model.predict(text), temperature)
    def predict(text):
        probabilities = scores(text)
        return max(probabilities, key=probabilities.get)
    def summarize(subset):
        result = metrics(subset, predict)
        result.pop("failures")
        result["accuracy_group_bootstrap_95"] = accuracy_interval(
            subset, [predict(r["text"]) == r["intent"] for r in subset])
        result["group_count"] = len({r["group_id"] for r in subset})
        result["language_id_accuracy"] = sum(identify_language(r["text"]) == r["language"] for r in subset) / len(subset)
        result["calibration"] = calibration_metrics(subset, scores)
        return result
    return {"overall": summarize(rows),
            "by_language": {lang: summarize([r for r in rows if r["language"] == lang])
                            for lang in sorted({r["language"] for r in rows})}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--source", required=True, help="Dataset provenance and version")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/external-intent-evaluation.json")
    args = parser.parse_args()
    try:
        rows = load_rows(args.dataset)
        report = {"source": args.source, "sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
                  "bootstrap": {"unit": "group_id", "repeats": 1000, "seed": 42},
                  "scope": "Frozen model; independence depends on dataset provenance.",
                  "results": evaluate_rows(rows)}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Report:", args.output)


if __name__ == "__main__":
    main()
