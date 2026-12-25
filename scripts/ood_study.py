"""Evaluate a lexical novelty detector using MASSIVE development and test splits."""
import argparse
from bisect import bisect_left, bisect_right
from functools import lru_cache
import json
from math import sqrt
from pathlib import Path
import random
import sys
import tarfile

from massive_benchmark import ROOT, CACHE, LOCALES
from synaptic.agents import dataset, features


def normalized(text):
    counts = features(text)
    norm = sqrt(sum(v * v for v in counts.values()))
    return {k: v / norm for k, v in counts.items()} if norm else {}


@lru_cache(maxsize=1)
def references():
    return [normalized(r["text"]) for r in dataset() if r["split"] == "train"]


def similarity(text):
    query = normalized(text)
    return max((sum(v * ref.get(k, 0) for k, v in query.items()) for ref in references()), default=0)


def metrics(inside, outside, threshold):
    false_flags = sum(v < threshold for v in inside)
    detected = sum(v < threshold for v in outside)
    sorted_inside = sorted(inside)
    wins = sum(len(inside) - bisect_right(sorted_inside, v) +
               .5 * (bisect_right(sorted_inside, v) - bisect_left(sorted_inside, v)) for v in outside)
    return {"in_domain_false_flag_rate": false_flags / len(inside),
            "out_of_domain_flag_rate": detected / len(outside),
            "auroc": wins / (len(inside) * len(outside))}


def run(path, limit, seed):
    samples = {"dev": [], "test": []}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            name = Path(member.name).name
            if not member.isfile() or name not in {l + ".jsonl" for l in LOCALES}:
                continue
            stream = archive.extractfile(member)
            rows = [json.loads(line) for line in stream if line.strip()]
            for split in samples:
                pool = [r["utt"] for r in rows if r["partition"] == split]
                samples[split].extend(random.Random(seed).sample(pool, min(limit, len(pool))))
    inside = {s: [similarity(r["text"]) for r in dataset() if r["split"] == s]
              for s in ("validation", "test")}
    outside = {s: [similarity(t) for t in texts] for s, texts in samples.items()}
    if not all([*inside.values(), *outside.values()]):
        raise ValueError("Missing development or test examples")
    candidates = sorted(set(inside["validation"] + outside["dev"]))
    threshold = max(candidates, key=lambda t: (
        sum(v >= t for v in inside["validation"]) / len(inside["validation"]) +
        sum(v < t for v in outside["dev"]) / len(outside["dev"]))) 
    return {"threshold": threshold, "seed": seed, "limit_per_locale": limit,
            "validation": metrics(inside["validation"], outside["dev"], threshold),
            "held_out": metrics(inside["test"], outside["test"], threshold),
            "counts": {"in_domain_test": len(inside["test"]), "out_of_domain_test": len(outside["test"])},
            "scope": "Threshold selected on bundled validation and MASSIVE dev. "
                     "Held-out in-domain examples are synthetic. Results are exploratory."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=CACHE)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 1 <= args.limit <= 1000:
        parser.error("Limit must be 1–1000")
    result = run(args.archive, args.limit, args.seed)
    (ROOT / "reports/ood-study.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
