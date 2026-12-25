"""Evaluate declared governance scenarios and measure local processing costs."""
import json
from pathlib import Path
import sys
from time import perf_counter
from statistics import median
import tempfile
import tracemalloc
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.agents import evaluate
from synaptic.models import Proposal
from synaptic import store

def main():
    cases = json.loads((ROOT / "backend/synaptic/data/governance_cases.json").read_text(encoding="utf8"))
    results = []
    for case in cases:
        output = evaluate(Proposal(**case["proposal"]), resource_exists=True)
        results.append({"name":case["name"], "expected":case["expected"],
                        "actual":output["decision"]["decision"],
                        "trace_complete": all(m["state"] == "completed" for m in output["messages"])})
    report = {"cases":results, "decision_accuracy":sum(r["actual"] == r["expected"] for r in results)/len(results),
              "always_allow_baseline_accuracy":sum(r["expected"] == "allow" for r in results)/len(results),
              "trace_completeness":sum(r["trace_complete"] for r in results)/len(results)}
    proposal = Proposal(**cases[0]["proposal"])
    evaluate(proposal, resource_exists=True)
    timings = []
    tracemalloc.start()
    for _ in range(50):
        start = perf_counter()
        evaluate(proposal, resource_exists=True)
        timings.append((perf_counter()-start)*1000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    with tempfile.TemporaryDirectory() as tmp:
        store.DB = Path(tmp) / "bench.sqlite3"
        with store.connection():
            pass
        start = perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: store.save(proposal.model_dump(), evaluate(proposal, resource_exists=True)), range(20)))
        elapsed = (perf_counter()-start)*1000
    report["benchmark"] = {"inference_samples":50, "median_ms_with_tracemalloc":median(timings),
                           "peak_traced_bytes":peak, "concurrent_writes":20, "workers":4,
                           "total_concurrent_ms":elapsed}
    output = ROOT / "reports/governance-evaluation.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,indent=2))
if __name__ == "__main__":
    main()
