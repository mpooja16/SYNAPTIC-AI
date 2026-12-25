# SYNAPTIC-AI completion report

## Latest validation update

The latest local run passed 63 backend tests and 12 browser tests. Automated axe checks cover all 17 workspaces and a populated mobile causal study. A contrast issue found by the mobile check was corrected. The compiled dashboard, API and worker smoke test passed.

The LaLonde report now includes balance diagnostics and sensitivity to three adjustment sets. Remaining imbalance in pretreatment earnings illustrates the limits of this analysis.

A Windows/Linux validation workflow and Compose acceptance check have been added in `.github/workflows/validation.yml` and `scripts/container_smoke.py`. Docker and hosted CI were unavailable for execution here. Local smoke testing exercised the acceptance check with a separate worker.

Additional changes include `scripts/production_smoke.py`, `scripts/lalonde_study.py`, `backend/tests/test_lalonde_diagnostics.py`, `frontend/e2e/accessibility.spec.ts`, `frontend/src/accessibility.css`, `compose.yaml` and `scripts/package.py`.

## Delivered

- Saved causal studies with user hypotheses, binary model configuration, baseline and intervention estimates, history, graph visualization and JSON export.
- A persistent benchmark registry for datasets and scenario sets. It compares frozen models and baselines, reports class metrics and calibration, and records decision consistency and timing.
- Clause-level intent predictions and review of differing clause intents.
- Operations metrics for workers, queue depth, job history and agent timing and failures.

## Files created

- `backend/synaptic/studies.py`
- `backend/synaptic/benchmarks.py`
- `backend/tests/test_studies.py`
- `backend/tests/test_clause_intents.py`
- `backend/tests/test_benchmarks.py`
- `frontend/src/StudyWorkbench.tsx`
- `frontend/src/BenchmarkManager.tsx`
- `docs/completion-inventory.md`
- `docs/implementation-update.md`
- `docs/research-registry.md`
- `docs/cybersecurity-evaluation-status.md`
- `docs/completion-report.md`

## Files modified

- `backend/synaptic/main.py`, `models.py`, `agents.py`, `jobs.py`
- `frontend/src/CausalExperiments.tsx`, `BenchmarkPanel.tsx`, `OperationsPanel.tsx`, `api.ts`
- `frontend/e2e/workbench.spec.ts`, `README.md`
- Generated evaluation reports, browser test report and source ZIP.

## Validation

| Check | Result |
| --- | --- |
| Backend | 63 passed |
| Frontend component tests | 3 passed |
| Chrome browser tests | 12 passed |
| TypeScript, ESLint, production build | Passed |
| Live API and restart smoke | Passed |
| Compiled dashboard smoke | Passed |
| Cybersecurity assessment | Not performed |

The backend test client emitted one Starlette deprecation warning. The benchmark tests used synthetic fixtures.

## Benchmark results

The bundled synthetic intent test split contains 18 examples. Character and word accuracy was 1.000, word-only accuracy 0.944 and majority accuracy 0.333. The governance script matched 8 of 8 expected decisions. These results do not establish generalization.

The independent MASSIVE stress test and exploratory LaLonde study are documented in [the validation update](validation-update.md). The independent corpus uses different intent labels. The observational study does not establish a causal effect.

## Remaining limitations

Independent in-domain annotations, stronger causal study designs, cross-host and Docker execution, manual assistive-technology testing and production deployment validation remain outstanding. Resource access and reviewer identity are unverified. Cybersecurity assessment and identity verification were outside the supported work. See [the inventory](completion-inventory.md).

## Windows run command

From the project root run

~~~powershell
.\.venv\Scripts\python.exe scripts/dev.py
~~~

Open http://127.0.0.1:5173. See [README](../README.md) for installation.

## Readiness

The application is an integrated, locally tested research prototype. Production readiness and real-world effectiveness remain unverified.
