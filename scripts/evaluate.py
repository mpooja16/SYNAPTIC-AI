"""Reproducible held-out intent evaluation using only training rows for fitting."""
import json
from collections import Counter
from pathlib import Path
import sys
from math import log

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.agents import (dataset, NaiveBayes, features, identify_language,
                             calibration_temperature, temperature_scale)

LABELS = ["archive", "allocate", "summarize"]

def words(text):
    return Counter({k: v for k, v in features(text).items() if k.startswith("w:")})

def metrics(rows, predict):
    matrix = {a: {b: 0 for b in LABELS} for a in LABELS}
    failures = []
    for row in rows:
        actual, predicted = row["intent"], predict(row["text"])
        matrix[actual][predicted] += 1
        if actual != predicted:
            failures.append({"text": row["text"], "actual": actual, "predicted": predicted})
    per_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        precision = tp / max(1, sum(matrix[a][label] for a in LABELS))
        recall = tp / max(1, sum(matrix[label].values()))
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1}
    return {"count": len(rows), "accuracy": sum(matrix[a][a] for a in LABELS) / max(1, len(rows)),
            "macro_f1": sum(v["f1"] for v in per_class.values()) / len(LABELS),
            "per_class": per_class, "confusion_matrix_actual_by_predicted": matrix, "failures": failures}

def calibration_metrics(rows, predict):
    bins = [{"count": 0, "confidence_sum": 0.0, "correct": 0} for _ in range(5)]
    nll = brier = 0.0
    for row in rows:
        scores = predict(row["text"])
        label = row["intent"]
        best = max(scores, key=scores.get)
        confidence = scores[best]
        bucket = bins[min(4, int(confidence * 5))]
        bucket["count"] += 1
        bucket["confidence_sum"] += confidence
        bucket["correct"] += int(best == label)
        nll -= log(max(scores[label], 1e-300))
        brier += sum((scores[c] - int(c == label)) ** 2 for c in LABELS)
    count = max(1, len(rows))
    ece = sum(abs(b["correct"] - b["confidence_sum"]) for b in bins) / count
    return {"negative_log_likelihood": nll / count, "multiclass_brier": brier / count,
            "ece_five_equal_width_bins": ece, "bins": bins}

def main():
    rows = dataset()
    seen = {}
    for row in rows:
        key = " ".join(row["text"].casefold().split())
        if key in seen:
            raise ValueError("Duplicate normalized example across dataset: " + key)
        seen[key] = row["split"]
    train = [r for r in rows if r["split"] == "train"]
    corpus = {label: [r["text"] for r in train if r["intent"] == label] for label in LABELS}
    full, word = NaiveBayes(corpus), NaiveBayes(corpus, words)
    majority = Counter(r["intent"] for r in train).most_common(1)[0][0]
    predictors = {"character_and_word": lambda s: max(full.predict(s), key=full.predict(s).get),
                  "word_only": lambda s: max(word.predict(s), key=word.predict(s).get),
                  "majority": lambda s: majority}
    report = {"dataset": "intent_seed.json", "training_count": len(train),
              "labels": LABELS, "splits": {}, "calibration_temperature": calibration_temperature()}
    for split in ("validation", "test"):
        subset = [r for r in rows if r["split"] == split]
        results = {}
        for name, predict in predictors.items():
            results[name] = {"overall": metrics(subset, predict),
                "by_language": {lang: metrics([r for r in subset if r["language"] == lang], predict)
                                for lang in sorted({r["language"] for r in subset})}}
        results["language_identification"] = {
            "accuracy": sum(identify_language(r["text"]) == r["language"] for r in subset) / max(1, len(subset)),
            "errors": [{"text": r["text"], "actual": r["language"], "predicted": identify_language(r["text"])}
                       for r in subset if identify_language(r["text"]) != r["language"]]}
        results["calibration"] = {
            "raw": calibration_metrics(subset, full.predict),
            "temperature_scaled": calibration_metrics(subset, lambda text: temperature_scale(full.predict(text), calibration_temperature()))}
        report["splits"][split] = results
    output = ROOT / "reports" / "intent-evaluation.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for split, results in report["splits"].items():
        for name in predictors:
            m = results[name]["overall"]
            print(f"{split} {name}: n={m['count']} accuracy={m['accuracy']:.3f} macro_f1={m['macro_f1']:.3f}")
    print("Report:", output)

if __name__ == "__main__":
    main()
