# Final completion audit

## Scope and verdict

The local simulation workbench has a six-stage pipeline, a persisted review
workflow, a separate job queue and a connected dashboard. The inspected code
supports a local research demonstration with the limitations below. Independent
research validation and deployment beyond the verified local containers remain open.

This was a targeted read-only source review followed by documentation creation.
The only newly executed functional check was an in-memory pipeline example
with bytecode writes disabled. Security and dependency vulnerability assessments
were not performed. Historical test results are identified separately in the
[verification report](TEST_VERIFICATION_REPORT.md).

## Findings

| Priority | Area and implementation | Evidence and conclusion | Correction or follow-up |
| --- | --- | --- | --- |
| Medium | Review queue in `frontend/src/main.tsx:71` and status mapping in `backend/synaptic/store.py:58` | Only `pending` runs appear in the queue. Governance `review` maps to `pending` and `escalate` maps to `escalated`. The reported absence is expected. Existing tests include `test_review_transition` and `test_missing_resource_escalates`. | Explain the distinction in the queue and show where escalated runs can be inspected. Add a focused UI assertion if this is changed. |
| Medium | Operations in `backend/synaptic/jobs.py:39` and synchronous creation in `backend/synaptic/main.py:139` | The monitor counts `runs` separately from `evaluation_jobs`. A direct run can produce one persisted evaluation and zero completed jobs. `jobs.complete` records a completed job only after queue processing. Existing job tests cover persistence and operations. | Label the two counters as synchronous/all runs and queued jobs where appropriate. Demonstrate the worker queue for job completion. |
| High for research | Intent model in `backend/synaptic/agents.py:122` and `backend/synaptic/data/intent_seed.json` | The classifier chooses among summarize, allocate and archive. Bank transfer is outside its trained categories. An in-memory example, “Transfer money from my bank account to another account,” returned archive, not a verified reproduction of the reported allocate result. No exact original input was supplied. | Use in-domain simulation examples for the demo. Collect independently labeled in-domain data before making generalization claims. Report the limited label set. |
| Medium | Trace in `backend/synaptic/agents.py:295`, `backend/synaptic/store.py:177`, and `frontend/src/main.tsx:129` | The complete ordered stage messages are stored in the run result and projected into agent executions. The audit event list is separate. `frontend/src/ResearchPanels.tsx:151` shows events, while Evidence shows agent messages. The in-memory check returned six completed stages. | Link the event view to the corresponding Evidence trace for clearer navigation. Verify the saved run through the run endpoint during the demo. |
| Low | Decisions in `backend/synaptic/agents.py:253` and prerequisites in `backend/synaptic/agents.py:181` | The actual decision values are allow, deny, review and escalate. Review corresponds to the requested human-approval concept. Missing prerequisites escalate unless an earlier denial applies. Tests cover review, rejection, denial precedence and escalation. | Use consistent display terminology in the demonstration. |
| Low | Job handling in `backend/synaptic/jobs.py` and `backend/synaptic/worker.py` | Jobs have persisted states, leases, retries and completion records. Existing tests cover idempotency, lease expiry and retry limits. | Demonstrate queued execution and a retry using the existing tests. |
| Medium | Causal analysis in `backend/synaptic/agents.py`, `backend/synaptic/causal_estimation.py` and `backend/synaptic/causal_lab.py` | Scenario exposure uses declared edge probabilities and impacts. Overlapping paths can double count. Experiments use authored models and the empirical study has conditional assumptions. | Present assumptions and limits with every research result. Independent application-specific studies remain necessary. |
| Medium | Deployment in `Dockerfile` and `compose.yaml` | Supplied Docker evidence confirms Compose validation, both images built, healthy API, HTTP 200 health response, dashboard loading, simulation mode and a running worker Python process. Container job processing was not verified. | Run a queued evaluation through the container worker and verify its persisted result before claiming container job processing. |
| Medium | Research in `docs/research-validation-2026.md` and `docs/study-and-operations.md` | MASSIVE evaluates language identification, and NSW provides an experimental comparison. Independent in-domain intent labels remain unavailable in the reviewed evidence. | Keep research conclusions bounded and collect independent annotations if required by the submission rubric. |
| Medium | Validation in `docs/final-validation-report.md` and `.github/workflows/validation.yml` | The earlier local suite passed. Hosted CI and cross-host operation were not executed during this review. Security and dependency vulnerability checks are unassessed. | Run the functional suite in the target environment and obtain a separate authorized security assessment. |

## Demonstration plan

1. Start the local workbench and create a simulated resource.
2. Submit an in-domain proposal, inspect its six messages in Evidence and
   demonstrate a pending review followed by approval or rejection.
3. Submit a proposal with a missing prerequisite and inspect its escalated
   status in the recent evaluations list.
4. Submit a queued job and observe its completion in Operations monitor.
5. Show the separate audit events and saved trace, then explain the research
   assumptions and deployment limitations.
