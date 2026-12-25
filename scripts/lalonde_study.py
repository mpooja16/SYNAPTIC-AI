"""Run an illustrative real-data standardization study on LaLonde data."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from math import sqrt
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.causal_estimation import estimate

URL = "https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/MatchIt/lalonde.csv"
CACHE = ROOT / ".cache/lalonde.csv"


def analyze(content):
    records = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    rows = [{"treatment": int(r["treat"]), "positive_earnings": int(float(r["re78"]) > 0),
             "married": int(r["married"]), "nodegree": int(r["nodegree"])} for r in records]
    adjusted = estimate(rows, "treatment", "positive_earnings", ["married", "nodegree"])
    arms = [[r["positive_earnings"] for r in rows if r["treatment"] == a] for a in (0, 1)]
    balance = balance_diagnostics(records, ("married", "nodegree"))
    sensitivity = {}
    for covariates in (["married"], ["nodegree"], ["married", "nodegree"]):
        key = "+".join(covariates)
        try:
            result = estimate(rows, "treatment", "positive_earnings", covariates, repeats=1000)
            sensitivity[key] = {"difference": result["standardized_risk_difference"],
                                "interval": result["conditional_bootstrap_95"]}
        except ValueError as exc:
            sensitivity[key] = {"unavailable": str(exc)}
    return {"source": URL, "sha256": hashlib.sha256(content).hexdigest(),
            "outcome": "1978 earnings greater than zero", "covariates": ["married", "nodegree"],
            "unadjusted_difference": sum(arms[1]) / len(arms[1]) - sum(arms[0]) / len(arms[0]),
            "adjusted": adjusted,
            "balance_diagnostics": balance, "adjustment_set_sensitivity": sensitivity,
            "scope": "Illustrative observational analysis. Covariate adjustment is incomplete; "
                     "selection bias and unmeasured confounding may remain. No causal effect is established."}


def balance_diagnostics(records, covariates):
    strata = Counter(tuple(r[k] for k in covariates) for r in records)
    arms = Counter((tuple(r[k] for k in covariates), r["treat"]) for r in records)
    if any(not arms[(key, str(a))] for key in strata for a in (0, 1)):
        raise ValueError("Overlap failed for balance diagnostics")
    weights = [strata[tuple(r[k] for k in covariates)] /
               arms[(tuple(r[k] for k in covariates), r["treat"])] for r in records]
    def mean(values, w):
        return sum(v * weight for v, weight in zip(values, w)) / sum(w)
    result = {}
    for field in ("married", "nodegree", "age", "educ", "re74", "re75"):
        values = [[float(r[field]) for r in records if int(r["treat"]) == a] for a in (0, 1)]
        means = [sum(v) / len(v) for v in values]
        sd = sqrt(sum(sum((x - means[a]) ** 2 for x in values[a]) / len(values[a])
                      for a in (0, 1)) / 2)
        weighted = [mean([float(r[field]) for r in records if int(r["treat"]) == a],
                         [w for r, w in zip(records, weights) if int(r["treat"]) == a]) for a in (0, 1)]
        result[field] = {"unadjusted_standardized_difference": (means[1] - means[0]) / sd if sd else None,
                         "weighted_standardized_difference": (weighted[1] - weighted[0]) / sd if sd else None}
    return {"variables": result, "standardizer": "Pooled unweighted within-arm standard deviation",
            "weighting": "Discrete stratum standardization using married and nodegree"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--csv", type=Path, default=CACHE)
    args = parser.parse_args()
    try:
        if args.download and not args.csv.exists():
            with urlopen(URL, timeout=60) as response:
                data = response.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError("Dataset exceeds size limit")
            args.csv.parent.mkdir(parents=True, exist_ok=True)
            args.csv.write_bytes(data)
        result = analyze(args.csv.read_bytes())
        (ROOT / "reports/lalonde-study.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    except (OSError, ValueError, KeyError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
