# Test verification report

## Newly observed in this review

An in-memory call to `evaluate` used a synthetic proposal with the text
“Transfer money from my bank account to another account” and the declared
action `allocate_compute`. The call supplied a local existence assumption
and no causal edges. It returned `escalate` and all six stages completed.
The predicted intent was `archive` with score approximately 0.894.
This is not a reproduction of the reported bank-transfer input, which was
not provided. No resource action was executed.

The interpreter ran with bytecode writes disabled. The review did not run
the full suite or start services.

## Earlier recorded verification

The previous local run and `docs/final-validation-report.md` report the
following outcomes.

| Check | Recorded result |
| --- | --- |
| Backend pytest | 77 passed, 0 failed, one deprecation warning |
| Frontend component tests | 3 passed, 0 failed |
| Playwright E2E | 14 passed, 0 failed |
| Automated accessibility | Three tests within the 14 E2E tests passed |
| ESLint, TypeScript, Vite build | Passed |
| Local compiled application and worker smoke | Passed |
| Clean temporary installation | Passed on Windows |

These are historical results, not new executions during this audit.

## Existing coverage relevant to the reported behavior

| Area | Test source | Evidence scope |
| --- | --- | --- |
| Review and escalation | `backend/tests/test_workbench.py` | Review transitions, missing resources, prerequisite escalation and expiry |
| Trace | `backend/tests/test_workbench.py` | Persistence and trace assertions |
| Worker queue | `backend/tests/test_jobs.py` | Job persistence, retries, leases and operations |
| Browser workflow | `frontend/e2e/workbench.spec.ts` | Review, escalation and queued completion workflows |
| Accessibility | `frontend/e2e/accessibility.spec.ts` | Automated desktop and mobile checks |

For a fresh local verification, use the commands in `README.md`.
Security and dependency vulnerability checks were not performed.

## Supplied Docker verification

Docker Compose configuration was validated, both images built successfully,
the API container was healthy, and `/api/health` returned HTTP 200. The
React dashboard loaded through Docker and simulation mode was confirmed.
The worker container and its Python process were running. These results were
provided by the user and were not independently rerun in this review.
Container worker job processing remains unverified.

## Current functional suite

The following commands completed successfully on Windows in this pass.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | 77 passed, 0 failed |
| `npm.cmd run test --prefix frontend` | 3 passed, 0 failed |
| `npm.cmd run lint --prefix frontend` | Passed |
| `npm.cmd run typecheck --prefix frontend` | Passed |
| `npm.cmd run build --prefix frontend` | Passed |
| `npm.cmd run test:e2e --prefix frontend` | 14 passed, 0 failed |

The total is 94 tests, matching the previous 94-test baseline. Three of the
browser tests cover automated accessibility. The browser run took about
3.1 minutes. The runner emitted a color-environment warning.
No hosted CI or container job-processing test was run in this pass.
