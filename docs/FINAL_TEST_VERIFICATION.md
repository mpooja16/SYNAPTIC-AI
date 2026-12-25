# Final test verification

## Local automated checks

The final functional verification ran on Windows from the project root.
All commands below exited successfully.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -B -m pytest backend/tests -q --disable-warnings -p no:cacheprovider` | 79 passed |
| `.\.venv\Scripts\python.exe -B -m pip check` | No broken requirements found |
| `npm.cmd --prefix frontend run test` | 3 passed |
| `npm.cmd --prefix frontend run lint` | Passed |
| `npm.cmd --prefix frontend run typecheck` | Passed |
| `npm.cmd --prefix frontend run build` | Passed |
| `npm.cmd --prefix frontend run test:e2e` | 15 passed |

The final run totals 97 tests, compared with the prior 94-test baseline
(77 backend, 3 frontend and 14 browser). The browser suite includes selected
desktop and mobile accessibility checks. This is automated coverage and does
not replace manual accessibility testing.

An earlier run caught a TypeScript callback mismatch and a browser fixture
that assumed a single effect invocation in React Strict Mode. Both were
corrected and the complete suite above was rerun. Test coverage percentages
were not measured in this run.

## Docker

`docker compose config --quiet` passed. A fresh image was built with
`docker build -t synaptic-final-validation:ed45a3f274214cceaad00b9f537294ee .`.
The isolated verification script was run with

```powershell
.\.venv\Scripts\python.exe -B scripts/verify_docker.py synaptic-final-validation:ed45a3f274214cceaad00b9f537294ee
```

The API returned simulation health and the dashboard HTML. A queued job
completed on its first attempt with six stage messages and two audit events.
The polling observed queued and completed; it did not observe running.
Both containers read the same SQLite counts of one run, one completed job and
two audit events. The run was retrievable after recreating the API against
the retained test volume. The test stopped its own containers and retained
the volume `synaptic-validation-fef4e92fed2e4eeb8b68025a91172bb3`.
The earlier independent check also retained
`synaptic-final-test-3b4e722c9d8542ca8367edd2ce1e040f`.
No existing deployment or volume was removed.

An initial ad hoc read-only SQLite query failed due to quoting. A corrected
query and the reusable script subsequently passed. This check does not
exercise lease expiry or retry in the new containers.

## Packaging

The source packaging script was exercised in a temporary copy. The archive
passed its CRC check and included the independent benchmark template.
The existing project ZIP was left unchanged.

The new submission archive `SYNAPTIC-AI-final-submission.zip` passed the
CRC check and included the readiness report and benchmark template.

## Research reproduction

In a temporary project copy, `scripts/evaluate.py`,
`scripts/evaluate_governance.py`, `scripts/evaluate_causal.py` and
`scripts/causal_study.py` all exited successfully with the default settings.
Intent test accuracy was 1.000 for character and word features, 0.944 for
word-only and 0.333 for the majority baseline. Governance fixture accuracy
was 1.000. The causal study used 30 trials with seed 42 and reported
conditional interval coverage of 26/30. These are authored or synthetic
studies. External dataset downloads and independent annotation were not
performed in this pass.
