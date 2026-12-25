"""Evaluate out-of-domain confidence on the official MASSIVE test split."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.agents import intent_model, temperature_scale, calibration_temperature, identify_language, policy

URL = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"
LOCALES = ("en-US", "ta-IN", "hi-IN", "es-ES", "fr-FR")
CACHE = ROOT / ".cache/massive-1.1.tar.gz"


def download(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".partial")
    try:
        with urlopen(URL, timeout=60) as response, temporary.open("wb") as out:
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 60 * 1024 * 1024:
                    raise ValueError("Archive exceeds download size limit")
                out.write(chunk)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def evaluate_archive(path, locales, limit, seed):
    model = intent_model()
    temperature = calibration_temperature()
    threshold = policy()["minimum_intent_score"]
    results = {}
    with tarfile.open(path, "r:gz") as archive:
        for locale in locales:
            members = [m for m in archive.getmembers() if m.isfile() and Path(m.name).name == locale + ".jsonl"]
            if len(members) != 1:
                raise ValueError("Missing or ambiguous locale: " + locale)
            stream = archive.extractfile(members[0])
            if stream is None:
                raise ValueError("Cannot read locale")
            rows = [json.loads(line) for line in stream if line.strip()]
            rows = [r for r in rows if r["partition"] == "test"]
            if not rows:
                raise ValueError("No test rows for " + locale)
            selected = random.Random(seed).sample(rows, min(limit, len(rows)))
            labels = Counter()
            flagged = language_correct = 0
            confidence_sum = 0.0
            for row in selected:
                scores = temperature_scale(model.predict(row["utt"]), temperature)
                ranked = sorted(scores, key=scores.get, reverse=True)
                score = scores[ranked[0]]
                labels[ranked[0]] += 1
                confidence_sum += score
                flagged += score < threshold or score - scores[ranked[1]] < .2
                language_correct += identify_language(row["utt"]) == locale.split("-")[0]
            n = len(selected)
            results[locale] = {"available_test_rows": len(rows), "sampled": n, "predicted_counts": dict(labels),
                               "mean_confidence": confidence_sum / n, "uncertainty_flag_rate": flagged / n,
                               "language_id_accuracy": language_correct / n}
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return {"source": URL, "attribution": "Amazon MASSIVE 1.1, CC BY 4.0, FitzGerald et al.",
            "sha256": digest,
            "seed": seed, "limit_per_locale": limit, "split": "test", "results": results,
            "scope": "General voice-assistant utterances used as an out-of-domain stress test. "
                     "Uncertainty flags are not validated OOD detection. MASSIVE labels do not match project labels."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Download the official archive if absent")
    parser.add_argument("--archive", type=Path, default=CACHE)
    parser.add_argument("--locales", nargs="+", default=list(LOCALES))
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 1 <= args.limit <= 10000 or any(l not in LOCALES for l in args.locales):
        parser.error("Use supported locales and a limit between 1 and 10000")
    try:
        if args.download and not args.archive.exists():
            download(args.archive)
        result = evaluate_archive(args.archive, args.locales, args.limit, args.seed)
        output = ROOT / "reports/massive-ood.json"
        output.write_text(json.dumps(result, indent=2), encoding="utf8")
    except (OSError, ValueError, tarfile.TarError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
