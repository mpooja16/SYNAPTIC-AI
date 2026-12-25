# Remaining work

## Prioritized implementation plan

1. **High · Container worker evidence.** Run a queued simulated evaluation
   against the Compose API, wait for the container worker to complete it,
   and retrieve the associated persisted run and trace. Extend
   `scripts/container_smoke.py` only if the existing check lacks this
   assertion. Container startup and dashboard loading were supplied as
   verified evidence, and container job processing is still unverified.
2. **High · Research evidence.** Collect independent in-domain intent labels
   and evaluate a frozen model using the existing study preparation tools.
   Document causal assumptions and sensitivity for the intended research
   question. These are research tasks requiring suitable data.
3. **Medium · Presentation.** Clarify pending review versus escalation in
   `frontend/src/main.tsx`, clarify run and job counters in
   `frontend/src/OperationsPanel.tsx`, and connect event investigation to
   the saved trace in `frontend/src/ResearchPanels.tsx`. Preserve the
   existing decision states and add focused browser assertions if implemented.
4. **Medium · External validation.** Record hosted CI, separate-host worker
   and manual accessibility results when those environments and reviewers
   are available.

The current local suite matches the 94-test baseline. These items do not
establish a need to rewrite the simulation pipeline.

## Before the final demonstration

| Priority | Task | Owner area and acceptance |
| --- | --- | --- |
| Medium | Clarify the review queue and escalation labels. | `frontend/src/main.tsx`. A pending run appears in Review queue and an escalated run remains visible in recent evaluations. |
| Medium | Clarify the two operation counters. | `frontend/src/OperationsPanel.tsx` and `backend/synaptic/jobs.py`. Direct evaluations and queued completions are described separately. |
| Medium | Connect event investigation to the saved trace. | `frontend/src/ResearchPanels.tsx` and `frontend/src/main.tsx`. A reviewer can locate all six stage messages for a completed run. |
| Low | Rehearse the simulation using supported intents. | `docs/FINAL_COMPLETION_AUDIT.md` and `backend/synaptic/data/intent_seed.json`. Demonstrate review, rejection or approval, escalation and a queued completion. |

These are presentation improvements. The reported queue and counter behavior
matches the current implementation. No application changes were made in the audit.

## Before stronger research or deployment claims

| Priority | Task | Owner area and acceptance |
| --- | --- | --- |
| High | Collect independently annotated in-domain multilingual intent data. | `docs/study-and-operations.md` and `scripts/evaluate_external.py`. Report held-out results with provenance and agreement. |
| High | Validate causal assumptions for the actual research question. | `backend/synaptic/causal_estimation.py` and `docs/research-validation-2026.md`. Document study design, assumptions and sensitivity. |
| High | Verify container job processing and cross-host operation. | `Dockerfile`, `compose.yaml` and `scripts/container_smoke.py`. Supplied evidence confirms container startup and dashboard health. Submit a queued job and verify its completed state and persisted run in the container deployment. Record separate-host results when available. |
| Medium | Complete manual accessibility review. | `frontend/src/` and `frontend/e2e/accessibility.spec.ts`. Record screen-reader and keyboard observations. |
| Medium | Run hosted CI and record its outcome. | `.github/workflows/validation.yml`. A hosted run provides evidence for the configured jobs. |

Security and dependency vulnerability assessment were outside this review.
Their status remains unassessed and needs independent authorized review.
