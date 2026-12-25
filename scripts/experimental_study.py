"""Compare standardization with an experimental NSW reference."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import random
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.causal_estimation import estimate

SOURCE = "https://vincentarelbundock.github.io/Rdatasets/csv/causaldata/nsw_mixtape.csv"
EXPERIMENT = ROOT / ".cache/nsw_mixtape.csv"
OBSERVATIONAL = ROOT / ".cache/lalonde.csv"


def rows_from(content, married_field):
    records = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    rows = []
    for r in records:
        row = {"treatment": int(r["treat"]), "positive_earnings": int(float(r["re78"]) > 0),
               "married": int(r[married_field]), "nodegree": int(r["nodegree"])}
        if any(value not in (0, 1) for value in row.values()):
            raise ValueError("Expected binary study fields")
        rows.append(row)
    if not rows or {r["treatment"] for r in rows} != {0, 1}:
        raise ValueError("Both treatment arms are required")
    return rows


def raw_difference(rows):
    arms = [[r["positive_earnings"] for r in rows if r["treatment"] == a] for a in (0, 1)]
    if not all(arms):
        raise ValueError("Both treatment arms are required")
    return sum(arms[1]) / len(arms[1]) - sum(arms[0]) / len(arms[0])


def permutation_test(rows, repeats=5000, seed=42):
    observed = abs(raw_difference(rows))
    outcomes = [r["positive_earnings"] for r in rows]
    n_treated = sum(r["treatment"] for r in rows)
    n_control = len(rows) - n_treated
    total = sum(outcomes)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(repeats):
        treated_sum = sum(rng.sample(outcomes, n_treated))
        difference = treated_sum / n_treated - (total - treated_sum) / n_control
        extreme += abs(difference) >= observed - 1e-12
    return {"two_sided_p": (extreme + 1) / (repeats + 1), "repeats": repeats, "seed": seed}


def analyze(experimental, observational):
    exp = rows_from(experimental, "marr")
    obs = rows_from(observational, "married")
    reference = raw_difference(exp)
    def summarize(rows):
        standardized = estimate(rows, "treatment", "positive_earnings", ["married", "nodegree"])
        return {"count": len(rows), "treated": sum(r["treatment"] for r in rows),
                "unadjusted_difference": raw_difference(rows), "standardized": standardized}
    return {"experimental_source": SOURCE,
            "experimental_sha256": hashlib.sha256(experimental).hexdigest(),
            "observational_source": "MatchIt LaLonde via Rdatasets",
            "observational_sha256": hashlib.sha256(observational).hexdigest(),
            "outcome": "1978 earnings greater than zero",
            "experimental": summarize(exp), "experimental_randomization_test": permutation_test(exp),
            "observational": summarize(obs),
            "observational_standardized_minus_experimental_raw":
                estimate(obs, "treatment", "positive_earnings", ["married", "nodegree"])[
                    "standardized_risk_difference"] - reference,
            "scope": "Experimental reference is an estimate with sampling uncertainty. "
                     "The samples may share treated participants. The permutation test assumes complete "
                     "random assignment under a sharp null. Differences do not establish estimator bias "
                     "or validate observational identification."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--experimental", type=Path, default=EXPERIMENT)
    parser.add_argument("--observational", type=Path, default=OBSERVATIONAL)
    args = parser.parse_args()
    if args.download and not args.experimental.exists():
        with urlopen(SOURCE, timeout=60) as response:
            content = response.read(1024 * 1024 + 1)
        if len(content) > 1024 * 1024:
            parser.error("Dataset exceeds size limit")
        args.experimental.parent.mkdir(parents=True, exist_ok=True)
        args.experimental.write_bytes(content)
    result = analyze(args.experimental.read_bytes(), args.observational.read_bytes())
    (ROOT / "reports/experimental-study.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2))
