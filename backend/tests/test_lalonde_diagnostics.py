from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from lalonde_study import balance_diagnostics


def test_standardization_balances_selected_covariates():
    rows = []
    for married, nodegree, treatment in [(0, 0, 0), (0, 0, 1), (1, 1, 0), (1, 1, 1), (1, 1, 1)]:
        rows.append({"married": str(married), "nodegree": str(nodegree), "treat": str(treatment),
                     "age": "30", "educ": "10", "re74": "0", "re75": "0"})
    result = balance_diagnostics(rows, ("married", "nodegree"))
    assert abs(result["variables"]["married"]["weighted_standardized_difference"]) < 1e-10
