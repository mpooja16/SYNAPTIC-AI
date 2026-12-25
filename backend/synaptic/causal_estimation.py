"""Discrete covariate standardization for observational studies."""
from collections import defaultdict
import random


def estimate(rows, treatment, outcome, covariates, repeats=1000, seed=42):
    if not rows or not covariates or len(set(covariates)) != len(covariates):
        raise ValueError("Rows and distinct adjustment covariates are required")
    if treatment == outcome or {treatment, outcome} & set(covariates):
        raise ValueError("Treatment, outcome and covariates must be distinct")
    if not 100 <= repeats <= 10000:
        raise ValueError("Bootstrap repeats must be between 100 and 10000")
    strata = defaultdict(lambda: [[], []])
    for row in rows:
        if any(k not in row or row[k] is None or row[k] == "" for k in [treatment, outcome, *covariates]):
            raise ValueError("Missing study value")
        if row[treatment] not in (0, 1) or row[outcome] not in (0, 1):
            raise ValueError("Treatment and outcome must be binary integers")
        key = tuple(str(row[k]) for k in covariates)
        strata[key][int(row[treatment])].append(int(row[outcome]))
    if any(not all(arms) for arms in strata.values()):
        raise ValueError("Overlap failed: every observed stratum needs both treatment arms")
    def effect(groups):
        return sum((len(a) + len(b)) / len(rows) * (sum(b) / len(b) - sum(a) / len(a))
                   for a, b in groups)
    groups = list(strata.values())
    point = effect(groups)
    rng = random.Random(seed)
    bootstrap = []
    for _ in range(repeats):
        sampled = [[rng.choices(arm, k=len(arm)) for arm in pair] for pair in groups]
        bootstrap.append(effect(sampled))
    bootstrap.sort()
    return {"count": len(rows), "strata": len(groups),
            "minimum_arm_count": min(len(arm) for pair in groups for arm in pair),
            "standardized_risk_difference": point,
            "conditional_bootstrap_95": [bootstrap[int(.025 * (repeats - 1))], bootstrap[int(.975 * (repeats - 1))]],
            "assumptions": ["Consistency", "No unmeasured confounding given selected covariates",
                            "Positivity", "Independent observations"],
            "interval_scope": "Resamples within strata and arms; treats observed stratum weights as fixed."}
