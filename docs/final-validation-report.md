# Final validation

## Windows local checks

| Check | Result |
| --- | --- |
| Backend pytest | 77 passed, 0 failed |
| Frontend component tests | 3 passed, 0 failed |
| ESLint | Passed |
| TypeScript | Passed |
| Vite production build | Passed |
| Compiled application and worker smoke | Passed |
| Live workflow and restart smoke | Passed |
| Clean temporary Python and npm installation | Passed |

Pytest emitted one Starlette test-client deprecation warning. The clean npm install reported an install-script warning and completed successfully.

## Browser checks

The Playwright runner exercises the dashboard against isolated FastAPI, Vite and worker processes. Automated axe checks cover the 17 workspaces and a populated mobile causal study.

`npm.cmd run test:e2e --prefix frontend` completed with 14 passed, 0 failed in 52.7 seconds. Three accessibility tests passed, including all 17 workspaces at desktop and 320-pixel mobile widths and a populated 390-pixel mobile research form. A browser test also verified the new language-results table.

## Deployment and research

The local compiled dashboard, API and worker were exercised. A clean temporary Windows installation built the frontend and imported the API. Docker and hosted CI were unavailable for execution. The remote worker was tested across local processes, not separate hosts.

The bundled intent and governance reports are synthetic. The MASSIVE stress test measures out-of-domain confidence and language identification. The LaLonde analysis includes balance and adjustment-set sensitivity diagnostics. It does not establish a causal effect.

The intent evaluation rerun scored 18/18 for character and word features, 17/18 for word features, and 6/18 for the majority baseline. The governance evaluation matched 8/8 expected decisions with complete traces. The synthetic causal evaluation reported association MAE 0.3123 and randomized estimate MAE 0.0100.

The new held-out MASSIVE language-profile evaluation used 500 examples per Latin locale. English accuracy was 92.2%, Spanish 94.6% and French 94.2%. The NSW experimental comparison used 445 records and a 614-record observational sample. See [research validation](research-validation-2026.md) for assumptions and limitations.

Cybersecurity assessment and credential or identity review were not performed.
