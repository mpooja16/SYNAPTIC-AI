"""Generate reproducible synthetic causal experiment results."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.causal_lab import SCENARIOS, ExperimentRequest, experiment


def main():
    results = [experiment(ExperimentRequest(scenario=name)) for name in SCENARIOS]
    metrics = {}
    for key in ("observational_association", "sample_observational_association", "randomized_estimate"):
        errors = [abs(r[key] - r["exact_effect"]) for r in results if r[key] is not None]
        metrics[key + "_mae"] = sum(errors) / len(errors) if errors else None
    report = {"scope": "Three synthetic models, one seed; illustrative errors only.", "metrics": metrics, "results": results}
    path = ROOT / "reports/causal-evaluation.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
