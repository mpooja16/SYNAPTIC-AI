# Test and validation report

## Backend

The current [JUnit report](../reports/pytest.xml) records 34 passing tests. The Starlette test client emits one deprecation warning about its httpx integration.

| Area | Expected | Actual |
| --- | --- | --- |
| Agent timeout and resource lookup | Escalation and evidence recorded | PASS |
| Agent trace and persistence | Six stages and stored record | PASS |
| Governance | Allow, deny, review and escalate | PASS |
| Review lifecycle | Approval, rejection and expiry recorded | PASS |
| Policy precedence | Denial takes precedence over missing prerequisites | PASS |
| Multilingual classification | Held-out English, Tamil, Tanglish, Hindi, Spanish and French examples | PASS |
| Context | Ambiguous input and differing previous action require review | PASS |
| Causal assessment | Path arithmetic and scenario comparison | PASS |
| Failure handling | Agent failure escalates, database failure returns 503 | PASS |
| Local execution | Verified result and repeat execution | PASS |
| Optional summary | Local HTTP fixture and fallback | PASS |

## Frontend and system

| Check | Expected | Actual |
| --- | --- | --- |
| ESLint | No errors | PASS |
| TypeScript | Type checking succeeds | PASS |
| Component rendering | Three tests | PASS, 3 |
| Vite production build | Bundle generated | PASS |
| Playwright Chrome | Six browser tests | PASS, 6 |
| Live smoke | Proxy, evaluation, approval, execution and restart persistence | PASS |
| Intent evaluation | Generate held-out metrics | PASS |
| Governance evaluation | Compare eight declared scenarios | PASS, 8 of 8 |
| Source archive | Integrity and required files | See final packaging check |

Browser cases cover navigation and research pages, resource creation and approval to execution, Tamil escalation, graph validation feedback, narrow viewport navigation, and mixed-language rejection and comparison. The navigation test checks console errors, uncaught page errors and failed HTTP responses. The invalid graph case intentionally receives HTTP 422.

Browser tests use isolated servers and a temporary database. Run `npm.cmd run test:e2e --prefix frontend` with Chrome installed. The runner uses Python on PATH and the project virtual environment. Set `PLAYWRIGHT_CHANNEL` to a supported installed Chromium channel when needed.

## Bugs found and fixed

- The initial browser test locators matched multiple evidence elements or failed to resolve a graph field. The tests now use exact accessible matches.
- Validation errors were generic. The UI now presents field-level API messages and offers a connection retry.
- A comparison could fail when the causal stage failed. It now returns a clear 503 response.
- High exposure and missing prerequisites had ambiguous precedence. Denial now takes priority.
- Windows file locks affected reused browser test output and Vite caches. Each browser run now uses an isolated temporary directory and dynamic ports.

- A missing favicon produced a browser console 404. The dashboard now supplies a bundled icon.

## Individual test results

These results come from [pytest.xml](../reports/pytest.xml) and [playwright.xml](../reports/playwright.xml).

| Test | Expected | Actual |
| --- | --- | --- |
| test_health_and_empty | Pass | PASS |
| test_persistence_and_trace | Pass | PASS |
| test_review_transition | Pass | PASS |
| test_deny_and_no_review | Pass | PASS |
| test_graph_validation | Pass | PASS |
| test_path_math | Pass | PASS |
| test_multilingual_and_incomplete_evidence | Pass | PASS |
| test_high_exposure_denied | Pass | PASS |
| test_rejection_persists | Pass | PASS |
| test_intent_mismatch_requires_review | Pass | PASS |
| test_execution_lifecycle | Pass | PASS |
| test_pending_expiry_and_escalation | Pass | PASS |
| test_registered_actions | Pass | PASS |
| test_agent_failure_escalates | Pass | PASS |
| test_scenario_comparison | Pass | PASS |
| test_execution_uses_evaluated_quantity | Pass | PASS |
| test_explanation_fallback | Pass | PASS |
| test_provider_failure_uses_policy | Pass | PASS |
| test_http_summary_provider | Pass | PASS |
| test_held_out_language_examples[en] | Pass | PASS |
| test_held_out_language_examples[ta] | Pass | PASS |
| test_held_out_language_examples[ta-en] | Pass | PASS |
| test_held_out_language_examples[hi] | Pass | PASS |
| test_held_out_language_examples[es] | Pass | PASS |
| test_held_out_language_examples[fr] | Pass | PASS |
| test_ambiguous_input_requires_review | Pass | PASS |
| test_previous_action_conflict_requires_review | Pass | PASS |
| test_comparison_reports_agent_failure | Pass | PASS |
| test_database_error_response | Pass | PASS |
| test_deny_precedes_missing_prerequisite | Pass | PASS |
| test_missing_resource_escalates | Pass | PASS |
| test_pending_review_expires_on_read | Pass | PASS |
| test_calibration_and_relationship_provenance | Pass | PASS |
| test_agent_timeout_escalates | Pass | PASS |
| navigation and research workspaces render | Pass | PASS |
| resource, review, execution and audit workflow | Pass | PASS |
| Tamil input and missing prerequisite escalation | Pass | PASS |
| invalid graph displays a validation message | Pass | PASS |
| narrow viewport navigation remains usable | Pass | PASS |
| mixed-language review and causal comparison | Pass | PASS |

## Scope

Cybersecurity-focused adversarial testing was not performed. The prototype uses synthetic data and local simulated resources. The checks do not establish production readiness or real-world safety effectiveness.

The updated suite also verifies missing-resource escalation, pending-review expiry, causal provenance, calibration metadata and agent timeout handling.
