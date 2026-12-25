"""Compare language identifiers on held-out MASSIVE test examples."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.agents import identify_language_legacy
from synaptic.language_identification import identify_latin

LOCALES = {"en-US": "en", "es-ES": "es", "fr-FR": "fr"}


def evaluate(path, limit=500, seed=42):
    results = {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            locale = Path(member.name).name.removesuffix(".jsonl")
            if not member.isfile() or locale not in LOCALES:
                continue
            if locale in results:
                raise ValueError("Duplicate locale")
            rows = [json.loads(line) for line in archive.extractfile(member) if line.strip()]
            texts = [r["utt"] for r in rows if r["partition"] == "test"]
            if not texts:
                raise ValueError("Missing test examples")
            selected = random.Random(seed).sample(texts, min(limit, len(texts)))
            results[locale] = {}
            for name, classifier in (("previous", identify_language_legacy), ("profile", identify_latin)):
                counts = Counter(classifier(text) for text in selected)
                correct = counts[LOCALES[locale]]
                abstained = counts["und"]
                results[locale][name] = {"count": len(selected), "correct": correct,
                    "accuracy": correct / len(selected), "coverage": 1 - abstained / len(selected),
                    "predictions": dict(counts)}
    if set(results) != set(LOCALES):
        raise ValueError("Missing locale")
    return {"source": "Amazon MASSIVE 1.1", "split": "test", "seed": seed,
            "limit_per_locale": limit, "results": results,
            "scope": "Latin-script language identification only. Training and testing use different official splits. "
                     "Parallel utterances may share templates. Results do not measure project intent accuracy."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / ".cache/massive-1.1.tar.gz")
    parser.add_argument("--limit", type=int, default=500)
    args = parser.parse_args()
    if not 1 <= args.limit <= 10000:
        parser.error("Limit must be between 1 and 10000")
    result = evaluate(args.archive, args.limit)
    (ROOT / "reports/language-profile-evaluation.json").write_text(
        json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2))
