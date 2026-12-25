"""Measure standardized estimates against a known synthetic causal effect."""
import argparse
import json
from pathlib import Path
import random
import sys
from math import sqrt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.causal_lab import BinarySCM, SCENARIOS
from synaptic.causal_estimation import estimate


def study(trials=30, samples=500, seed=42):
    if not 1 <= trials <= 200 or not 100 <= samples <= 10000:
        raise ValueError("Use 1–200 trials and 100–10000 samples")
    model = BinarySCM(SCENARIOS["confounded"][1])
    def risk(a):
        return sum(w * s["delay"] for s, w in model.distribution({"review": a}))
    truth = risk(1) - risk(0)
    rng = random.Random(seed)
    results = []
    for _ in range(trials):
        rows = [model.sample(rng) for _ in range(samples)]
        arms = [[r["delay"] for r in rows if r["review"] == a] for a in (0, 1)]
        raw = sum(arms[1]) / len(arms[1]) - sum(arms[0]) / len(arms[0]) if all(arms) else None
        try:
            adjusted = estimate(rows, "review", "delay", ["workload"], repeats=100, seed=rng.randrange(2**31))
            lo, hi = adjusted["conditional_bootstrap_95"]
            results.append((raw, adjusted["standardized_risk_difference"], lo <= truth <= hi))
        except ValueError:
            continue
    def summary(index):
        errors = [r[index] - truth for r in results if r[index] is not None]
        return {"count": len(errors), "bias": sum(errors) / len(errors) if errors else None,
                "rmse": sqrt(sum(e * e for e in errors) / len(errors)) if errors else None}
    return {"scope": "Synthetic confounded SCM; conditional bootstrap with 100 resamples per trial.",
            "trials": trials, "samples": samples, "seed": seed, "true_effect": truth,
            "overlap_failures": trials - len(results), "unadjusted": summary(0), "adjusted": summary(1),
            "conditional_interval_coverage": sum(r[2] for r in results) / len(results) if results else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--samples", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        result = study(args.trials, args.samples, args.seed)
    except ValueError as exc:
        parser.error(str(exc))
    path = ROOT / "reports/causal-study.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
