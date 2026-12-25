# Implementation update

## Created

- `backend/synaptic/studies.py` for saved causal studies.
- `backend/synaptic/benchmarks.py` for versioned research assets and reports.
- `backend/tests/test_studies.py`, `test_clause_intents.py` and `test_benchmarks.py`.
- `frontend/src/StudyWorkbench.tsx` and `BenchmarkManager.tsx`.
- This record and the [feature inventory](completion-inventory.md).

## Modified

- `backend/synaptic/main.py` for study and benchmark APIs.
- `backend/synaptic/models.py` and `agents.py` for clause evidence and review handling.
- `backend/synaptic/jobs.py` for operations metrics.
- `frontend/src/CausalExperiments.tsx`, `BenchmarkPanel.tsx`, `OperationsPanel.tsx` and `api.ts`.
- `frontend/e2e/workbench.spec.ts` for saved-study and benchmark workflows.

## Boundaries

Resource existence does not establish user authorization or access. Reviewer identity remains self-reported. Cybersecurity assessment, adversarial testing and identity verification were outside the supported work. No security assurance is claimed. The application remains simulation-only.

## Windows execution

From the repository root run

~~~powershell
.\.venv\Scripts\python.exe scripts/dev.py
~~~

For a fresh environment, follow the installation instructions in [README](../README.md).
