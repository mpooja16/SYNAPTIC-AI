# Architecture

## Problem and objective

The workbench explores how multilingual proposals can be interpreted, assessed against declared causal assumptions and routed through a traceable governance workflow. Its objective is reproducible local experimentation with bounded simulated actions.

## System boundary

SYNAPTIC-AI is a local research workbench. React communicates with FastAPI through the Vite proxy. The backend analyzes proposals, persists evidence in SQLite and performs registered transformations on local simulated resources after governance. It does not connect the action registry to external systems.

## Layers

| Layer | Implementation |
| --- | --- |
| Input | Pydantic proposal validation, Unicode script detection and normalization |
| Intent | Locally fitted character and word multinomial naïve Bayes, class scores, similarity and entity extraction |
| Context | Declared resource, prior action, scope, prerequisites and ambiguity checks |
| Coordination | Ordered in-process stages with timed messages and failed/skipped states |
| Causal assessment | Directed acyclic graph traversal, path likelihood and impact, configurable outcome taxonomy |
| Governance | Versioned policy, disposition and reasons |
| Runtime | Registered local resource transformations, approval expiry, verification and idempotent results |
| Explanation | Recorded evidence, policy summary and optional provider-generated summary |
| Persistence | SQLite transactions, versioned schema and queryable projections |
| Interface | Dashboard, proposal editor, review queue, evidence, graph paths, comparisons and reports |

## Request lifecycle

1. Validate the proposal and graph. Action and quantity are recorded with the proposal.
2. Run intent, context and causal stages. Each stage receives structured data from the coordinator.
3. Governance resolves declared scope, exposure, missing prerequisites, resource existence, uncertainty and contextual differences. Denial takes precedence over escalation, followed by review and allow.
4. Coordination produces allow, deny, review or escalate. A failed stage produces an escalation and skips subsequent stages.
5. Audit records the ordered evidence. Store the proposal, result and relational projections in one transaction.
6. A pending proposal can receive one approval or rejection before its pending deadline. Expiry is recorded on access. Approval expires on attempted execution after the configured interval.
7. Execution checks the recorded disposition, applies the registered transformation and reads the resulting value back in the same transaction. A repeated request returns the existing result.

## Agent contracts

The input schema is `Proposal`. Agent messages contain agent, state, duration_ms and output. Intent includes original and normalized input, language, primary and secondary intent, scores, entities, similarity and ambiguity. Context records agreement and missing prerequisites. Causal output records paths, exposure, taxonomy and assumptions. Governance outputs decision, policy version and reasons. Coordination and audit preserve the disposition and evidence.

The default workflow uses in-process components with one trained classifier. Stages are sequential because governance depends on earlier results. Local failures and stage timeouts escalate. A bounded worker pool limits concurrent stage calls. A timed-out running Python thread may continue until it returns.

The durable job queue can run evaluations in separate local processes. An optional remote research worker computes intent and causal evidence over HTTP; the coordinator retains context, governance, coordination and audit. Remote evidence cannot produce an automatic allow. Separate-host deployment has not been validated. There is no distributed cancellation.

## Data model

The runs table retains the original proposal and trace. Schema version 1 adds resources, executions and audit events. Version 2 adds agent execution, intent, context, threat, causal relationship, policy, decision, approval, model evaluation and configuration projections. Existing runs are backfilled during migration. SQLite transactions keep new projections consistent with the original record. Evaluation reports are imported into the database when viewed. The versioned SQL is in the migrations directory.

The queue, worker activity, causal studies and research registry initialize their own tables on use. They share the local SQLite database. Study configurations and benchmark assets are stored with their results. See [research registry](research-registry.md) and [advanced runtime](advanced-runtime.md).

## API

FastAPI publishes the current request schemas at /docs.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/health | Local process status |
| POST / GET | /api/runs | Evaluate or list recent runs |
| GET | /api/runs/{id} | Read a run |
| POST | /api/runs/{id}/review | Record a pending review |
| POST / GET | /api/resources | Create or list local resources |
| POST / GET | /api/runs/{id}/execute or execution | Execute or read a verified result |
| GET | /api/runs/{id}/events | Read persistent events |
| POST | /api/runs/{id}/explanation | Generate a decision summary |
| POST | /api/scenarios/compare | Compare two declared proposals |
| GET | /api/evaluation | Read and record the intent report |
| GET | /api/config | Read active policy |

## Implementation milestones

1. Preserve the original working API, dashboard and classifier baseline.
2. Add reproducible data splits, language identification and structured context.
3. Add timed orchestration, causal taxonomy and scenario comparisons.
4. Implement local action registry, review expiry and audit events.
5. Add schema migrations and projections, then connect research workspaces.
6. Run tests, evaluation and restart checks. Record limitations and package source.

## Evidence boundaries

The resource lookup checks existence in the local database. It does not establish user identity. Causal edges and optional notes are labeled user-declared. Structural validation checks acyclicity and limits traversal size. Unreachable relationships and outcomes are recorded for review.
