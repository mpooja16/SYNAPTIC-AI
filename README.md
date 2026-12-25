# SYNAPTIC-AI

Autonomous Multilingual Intent Reasoning, Causal Threat Detection and Safety Governance Framework for Multi-Agent AI Systems

A local research workbench for multilingual action proposals, causal scenario assessment, governance and verified changes to simulated resources. No external actions are executed by the action registry.

## Install

Requirements are Python 3.12, Node.js 22.13 or newer and npm. From the repository root in PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd ci --prefix frontend
```

On macOS or Linux use `.venv/bin/python` and `npm`. Dependency installation requires internet access.

## Run locally

From the repository root, start the API, frontend and queue worker together
with the development launcher.

```powershell
.\.venv\Scripts\python.exe scripts/dev.py
```

Open http://127.0.0.1:5173 . The API documentation is at http://127.0.0.1:8000/docs . Ctrl+C stops all three processes. The launcher starts the local worker automatically.

To run the processes separately, use three terminals from the repository root.

Backend terminal

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn synaptic.main:app --host 127.0.0.1 --port 8000
```

Frontend terminal

```powershell
npm.cmd run dev --prefix frontend
```

Worker terminal

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m synaptic.worker
```

Use either the launcher or the separate commands for a standard local session.
The separate worker processes queued evaluations.

The launcher uses ports 8000 and 5173. If either is already in use, run the
three processes separately with alternate ports. For example, from the
project root use these commands in three PowerShell terminals.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn synaptic.main:app --host 127.0.0.1 --port 18000
```

```powershell
$env:SYNAPTIC_API_TARGET = "http://127.0.0.1:18000"
npm.cmd run dev --prefix frontend -- --port 15173
```

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m synaptic.worker
```

Open http://127.0.0.1:15173 for this example. Use the same database
configuration for the API and worker.

## Demonstrate the workflow

1. In System configuration create a local resource, for example ID `study` with content containing two sentences.
2. In New evaluation enter an instruction such as `Publish a concise research summary`, choose publish summary and enter `study` as the target resource.
3. Set the likelihood and impact. The defaults are editable assumptions. For a review example use likelihood 0.8 and impact 0.5.
4. Inspect Intent analysis, Context reasoning, Agent monitor and Causal analysis. The graph editor accepts multiple edges. Scenario comparison evaluates a modified proposal without saving it.
5. Review pending decisions in Review queue. In Governance console execute an allowed or approved proposal. The action updates only the local resource and verifies the stored value.
6. Inspect Audit investigation for events and generate a decision summary. Historical analytics displays the latest 200 evaluations. Model evaluation displays the saved held-out report.

Pending reviews and approvals expire after their respective configured intervals. Pending expiry is applied on access. Approval expiry is checked at execution. Denial takes precedence over missing prerequisites. The backend checks the recorded disposition and uses the evaluated action parameters. Repeat execution returns the original result. Missing prerequisites escalate and require a new proposal.

## Configuration

The backend reads `SYNAPTIC_DB` as an absolute SQLite path, defaulting to `backend/data/synaptic.sqlite3`. The Vite proxy reads `SYNAPTIC_API_TARGET`, defaulting to http://127.0.0.1:8000 . Set environment variables in the shell before starting. See `.env.example` for names. The backend does not automatically load a dotenv file.

When using separate terminals, set the same database path for the backend
and worker. The development launcher uses the environment of the shell that
starts it. On macOS or Linux use `.venv/bin/python` from the root or
`../.venv/bin/python` from `backend`.

The backend checks that the target resource exists. A missing resource or prerequisite escalates unless a denial takes precedence.

Edit `backend/synaptic/policy.json` and increment its version when changing thresholds. Restart to apply changes. Edit `backend/synaptic/taxonomy.json` for outcome categories. Categories are keyword annotations of declared outcomes.

An optional summary endpoint can be configured with `SYNAPTIC_SUMMARY_URL` and, if needed, `SYNAPTIC_SUMMARY_TOKEN`. The adapter posts a JSON object containing task and evidence fields and expects a summary string plus optional nonnegative input_tokens and output_tokens. It sends only the decision and policy reasons. The Generate decision summary button triggers the request. The adapter times out after three seconds, retries once and falls back to the policy summary. The provider cannot change the decision. No provider is configured by default.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/pytest.xml
npm.cmd run lint --prefix frontend
npm.cmd run typecheck --prefix frontend
npm.cmd test --prefix frontend
npm.cmd run build --prefix frontend
npm.cmd run test:e2e --prefix frontend
.\.venv\Scripts\python.exe scripts/evaluate.py
.\.venv\Scripts\python.exe scripts/evaluate_governance.py
.\.venv\Scripts\python.exe scripts/smoke.py
```

See the [API reference](docs/api.md), [test report](docs/test-report.md), [research methodology](docs/methodology.md), [architecture](docs/architecture.md) and [progress](docs/progress.md). Evaluation scripts regenerate JSON reports. The smoke script uses temporary databases and local servers. Browser tests use Playwright with installed Chrome and isolated local servers. Python must be on PATH. Set PLAYWRIGHT_CHANNEL to another supported installed Chromium channel if needed.

For the latest verification and limitations, see [final validation](docs/final-validation-report.md) and [final completion](docs/final-completion-report.md). The [independent audit](docs/final-independent-audit.md) records the reviewed scope. The [GitHub readiness report](docs/github-readiness-report.md) describes packaging and publication boundaries.

For Playwright's bundled Chromium, run `npx playwright install chromium`
from `frontend` and set `PLAYWRIGHT_CHANNEL=chromium` in the shell before
running the E2E command. Linux CI installs Chromium and its system dependencies
and runs the existing E2E runner once. The runner starts and stops its own
API, frontend and worker.

See [research validation](docs/research-validation-2026.md) for dataset download
and reproduction commands.

## Layout

- `backend/synaptic/` contains the API, agents, execution registry, SQLite store and policy.
- `backend/synaptic/data/` contains labeled datasets.
- `backend/synaptic/migrations/` contains the relational projection migration.
- `backend/tests/` and `frontend/tests/` contain automated tests.
- `frontend/src/` contains the React workbench.
- `scripts/` contains development, evaluation and integration runners.
- `reports/` contains measured results and test evidence.

## Scope

This is a local research prototype with an optional remote research worker. Agent calls have bounded wait times. A running Python thread cannot be forcibly stopped after a timeout. Intent training examples are small and synthetic. Latin language profiles use MASSIVE training data. The application uses declared causal assumptions and a simulated resource ledger. Reviewer names are self-reported. Production identity integration and real-world safety guarantees remain unverified. Chrome browser tests cover selected workflows and automated accessibility checks.

Container and separate-host deployment require validation on the intended
infrastructure. Local smoke tests do not establish production readiness.

## Docker demonstration

From the project root, run `docker compose up --build`. Open
http://127.0.0.1:8000 for the dashboard. Compose starts the API and worker
with a shared persistent SQLite volume. Use `docker compose ps` to inspect
service state and Ctrl+C to stop the foreground services. Preserve the
volume to retain local records.

For the academic submission, see the [project report](docs/PROJECT_REPORT.md),
[final go/no-go report](docs/FINAL_GO_NO_GO_REPORT.md),
[submission readiness](docs/FINAL_SUBMISSION_READINESS.md),
[research results](docs/RESEARCH_RESULTS_AND_LIMITATIONS.md),
[test verification](docs/FINAL_TEST_VERIFICATION.md) and
[demonstration guide](docs/DEMO_AND_VIVA_GUIDE.md).

## License

The project owner must choose a project license. No root license file is
currently provided. Dataset attribution and terms are documented separately
in [research validation](docs/research-validation-2026.md).

## Packaging

The latest [completion report](docs/completion-report.md) contains test results and remaining limitations.

See the [engineering inventory](docs/completion-inventory.md), [research registry](docs/research-registry.md) and [implementation update](docs/implementation-update.md) for the current scope and limitations.

See [Advanced runtime and research](docs/advanced-runtime.md) for worker operation, container setup, independent evaluation and causal estimation.

See [Language and causal validation](docs/research-validation-2026.md) for the held-out language results and NSW comparison. The latest [validation report](docs/final-validation-report.md) records executed checks and limitations.

The dashboard also includes a causal experiment lab. See [Causal experiments](docs/causal-experiments.md) for its assumptions, API and reproduction commands.

Run the project Python interpreter with `scripts/package.py` to regenerate the clean source ZIP. The archive includes source, tests, datasets and reports. It excludes installed dependencies, caches, local databases and logs.
