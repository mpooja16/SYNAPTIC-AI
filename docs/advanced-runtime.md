# Advanced runtime and research

## Local workers

Run `python scripts/dev.py` from the workspace root using the project interpreter to start the API, dashboard and one worker. Alternatively, from `backend`, run `python -m synaptic.worker` alongside the API. Multiple worker processes can share the same local SQLite database. All processes must use the same `SYNAPTIC_DB` path if overriding the default. Use `--once` to process at most one job or `--poll 2` to change the idle interval.

The Worker queue page submits evaluations. The Operations monitor displays persisted job counts and workers seen within 60 seconds. The API accepts `POST /api/jobs` with an `idempotency_key` and a `proposal`. Reusing a key with different proposal content returns 409. Read job state with `GET /api/jobs/{id}`. Request IDs are excluded from the deduplication fingerprint.

Workers claim jobs using SQLite write transactions. A renewable 45-second lease and unique token prevent an expired worker from committing a result. Run creation and job completion share a transaction. Failed jobs are retried up to three attempts. An evaluation may run more than once after a lease expires. Jobs do not execute resource transformations. SQLite is intended for a single host with a local filesystem. This runtime does not provide cross-host scheduling or cancellation of running Python threads.

## Local containers

With Docker and Compose installed, run `docker compose up --build` from the root. Open http://127.0.0.1:8000. The API serves the compiled dashboard and a worker shares the named data volume. Stop with `docker compose down`. The volume persists until explicitly removed. This is a local deployment configuration. Container builds require access to package registries. Validate it in the intended environment before use.

For a non-container build, run `npm.cmd run build --prefix frontend` and start Uvicorn from `backend`. The API mounts the built dashboard when the process starts. Run a worker separately if using the queue.

## Independent multilingual evaluation

Prepare UTF-8 JSONL with one object per line containing `text`, `intent` (summarize, allocate or archive), `language` and `group_id`. Group related examples from the same source under the same ID. Use data you have permission to evaluate. The script rejects exact normalized duplicates and bundled examples. It cannot establish independence or detect paraphrase leakage.

~~~powershell
.\.venv\Scripts\python.exe scripts/evaluate_external.py study.jsonl --source "Study name and version"
~~~

The report includes a dataset hash, per-language metrics, calibration and group-bootstrap accuracy intervals. It contains aggregates rather than example text. The Model evaluation page reads the default report path. A one-group subset has no bootstrap interval. The frozen model is not fitted to the external rows.

## Observational causal estimation

Provide JSONL with binary treatment and outcome fields and discrete pre-treatment covariates. Choose adjustment variables based on the study design. For example:

~~~powershell
.\.venv\Scripts\python.exe scripts/estimate_causal.py study.jsonl --treatment review --outcome delay --covariates workload
~~~

The estimator standardizes arm-specific risks over observed strata and refuses strata without both arms. Its bootstrap interval conditions on observed stratum weights. Interpretation requires consistency, positivity, independent observations and no unmeasured confounding given the selected variables. These assumptions are not verified by the software. Continuous covariates and clustered studies require a different analysis design.

Run a controlled simulation study with:

~~~powershell
.\.venv\Scripts\python.exe scripts/causal_study.py --trials 30 --samples 500 --seed 42
~~~

The report compares bias and RMSE against the known synthetic effect and reports conditional interval coverage and overlap failures. Real-world causal validation requires an independently designed study.
