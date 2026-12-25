# SYNAPTIC-AI — System Architecture

## 1. Overview

SYNAPTIC-AI is a modular, simulation-based AI governance research workbench. It evaluates multilingual proposals through a structured pipeline involving intent recognition, contextual analysis, causal assessment, governance enforcement, coordination and audit generation.

The system is designed to make proposed AI actions more traceable, explainable and controllable before they are applied to local simulated resources.

Its architecture separates request processing, reasoning stages, governance decisions, controlled execution and evidence persistence.

## 2. Design Objectives

The architecture follows these principles:

- **Modularity:** Each processing stage has a defined responsibility.
- **Traceability:** Decisions retain structured evidence and execution history.
- **Governance:** Configured policies determine whether actions can proceed.
- **Human oversight:** Sensitive or uncertain decisions can require human approval.
- **Reproducibility:** Local experiments and evaluations can be repeated.
- **Bounded execution:** Actions are restricted to registered simulated resources.
- **Consistency:** Database transactions maintain relationships between runs, decisions and execution records.

## 3. High-Level System Architecture

```mermaid
flowchart TD
    USER["User / Proposed Action"]
    UI["React + TypeScript Frontend"]
    API["FastAPI Backend"]
    VALID["Proposal Validation"]

    INTENT["1. Intent Analysis"]
    CONTEXT["2. Context Analysis"]
    CAUSAL["3. Causal Assessment"]
    GOVERN["4. Governance Engine"]
    COORD["5. Coordination"]
    AUDIT["6. Audit and Evidence"]

    DECISION{"Governance Disposition"}
    ALLOW["ALLOW"]
    DENY["DENY"]
    REVIEW["REQUIRE HUMAN APPROVAL"]
    ESCALATE["ESCALATE"]

    RUNTIME["Local Simulated Action Registry"]
    VERIFY["Execution Verification"]
    DB[("SQLite Database")]
    WORKER["Background Worker"]
    REMOTE["Optional Research Worker"]

    USER --> UI
    UI --> API
    API --> VALID
    VALID --> INTENT
    INTENT --> CONTEXT
    CONTEXT --> CAUSAL
    CAUSAL --> GOVERN
    GOVERN --> COORD
    COORD --> AUDIT
    AUDIT --> DECISION

    DECISION --> ALLOW
    DECISION --> DENY
    DECISION --> REVIEW
    DECISION --> ESCALATE

    ALLOW --> RUNTIME
    REVIEW --> RUNTIME
    RUNTIME --> VERIFY
    VERIFY --> DB

    DENY --> DB
    ESCALATE --> DB
    AUDIT --> DB

    DB --> API
    API --> UI

    WORKER <--> API
    REMOTE -. Optional evidence .-> INTENT
    REMOTE -. Optional evidence .-> CAUSAL
```

The diagram represents the logical processing architecture. The optional research worker is not required for the default local workflow.

## 4. Technology and Architectural Layers

| Layer | Implementation | Responsibility |
|---|---|---|
| Interface | React, TypeScript, Vite | User interaction and visualization |
| API | FastAPI, Pydantic | Request validation and service endpoints |
| Intent | Character and word Multinomial Naive Bayes | Intent classification and language-related analysis |
| Context | Structured context evaluator | Resource, scope and prerequisite checks |
| Causal | Directed acyclic graph processing | Path analysis, likelihood and impact assessment |
| Governance | Versioned policy engine | Decision, disposition and reason generation |
| Coordination | In-process orchestration | Ordered stages, timing and failure handling |
| Runtime | Local action registry | Controlled simulated resource transformations |
| Explanation | Evidence and optional provider-generated summaries | Decision interpretation |
| Persistence | SQLite | Runs, policies, events and execution records |
| Background processing | Local worker and optional research worker | Asynchronous evaluation workloads |

## 5. Six-Stage Governance Pipeline

### Stage 1 — Intent Analysis

Identifies the requested intent using a locally fitted character and word Multinomial Naive Bayes classifier.

Outputs include:

- Original and normalized input.
- Language identification.
- Primary and secondary intent.
- Classification scores.
- Extracted entities.
- Similarity and ambiguity information.

### Stage 2 — Context Analysis

Evaluates the proposal against the available contextual information.

Checks include:

- Declared resource.
- Previous actions.
- Requested scope.
- Required prerequisites.
- Resource availability.
- Contextual ambiguity.

### Stage 3 — Causal Assessment

Evaluates declared causal relationships using directed acyclic graph traversal.

The stage considers:

- Causal paths.
- Path likelihood.
- Potential impact.
- Exposure.
- Configured outcome taxonomy.
- Declared assumptions.

Causal relationships are based on supplied assumptions and do not establish real-world causal effects.

### Stage 4 — Governance Engine

Applies the configured and versioned governance policy.

It evaluates the available evidence and produces a disposition with supporting reasons.

The four possible dispositions are:

| Decision | Meaning |
|---|---|
| ALLOW | The proposal satisfies configured governance requirements |
| DENY | A configured policy prevents the proposed action |
| REQUIRE_HUMAN_APPROVAL | Human review is required |
| ESCALATE | Further investigation is necessary |

The policy engine applies a defined precedence order: denial, escalation, human review and then allowance.

### Stage 5 — Coordination

Coordinates the processing stages and their outputs.

Responsibilities include:

- Ordered stage execution.
- Execution duration tracking.
- Agent message collection.
- Failed and skipped stage recording.
- Timeout handling.
- Final disposition coordination.

The default implementation uses sequential in-process components rather than six independent LLM agents.

### Stage 6 — Audit and Evidence

Records the decision process and supporting evidence.

Audit information includes:

- Stage outputs.
- Governance disposition.
- Policy version.
- Decision reasons.
- Execution events.
- Verification results.

This provides a traceable record for subsequent inspection.

## 6. Request and Execution Lifecycle

1. A user submits a proposal through the React interface.
2. The FastAPI backend validates the request and its declared graph.
3. Intent, context and causal assessment stages process the proposal.
4. The governance engine evaluates the available evidence against configured policies.
5. Coordination determines the final disposition.
6. Audit records the ordered evidence and decision.
7. The proposal, result and relational projections are persisted in SQLite.
8. A proposal requiring approval can enter the human review workflow.
9. Approved and permitted requests can proceed through the registered local action workflow.
10. The runtime applies the simulated transformation and verifies the resulting resource value.
11. Execution results and audit events are retained for inspection.

Execution is restricted to registered local simulated resources. The action registry is not connected to external production systems.

## 7. Runtime and Failure Handling

The default workflow uses in-process components coordinated through a bounded worker pool.

Failure handling includes:

- Stage failures produce escalation.
- Failed stages prevent subsequent stages from proceeding.
- Stage execution durations are recorded.
- Configured timeouts limit waiting for stage completion.
- A timed-out Python thread may continue running until it returns.

The durable job queue supports evaluation through separate local processes.

An optional remote research worker can compute intent and causal evidence over HTTP. The main coordinator retains responsibility for context, governance, coordination and audit.

Remote evidence cannot independently produce an automatic ALLOW decision.

Separate-host deployment and distributed cancellation have not been validated.

## 8. Runtime Governance and Approval

The runtime uses a registered local resource action mechanism.

Its safeguards include:

- Recorded governance disposition checks.
- Human approval and rejection.
- Pending review deadlines.
- Approval expiry checks.
- Execution verification.
- Idempotent execution results.
- Transactional persistence.

The runtime reads the resulting resource value after a transformation to verify the recorded result.

Repeated execution requests return the existing result rather than applying the same transformation again.

## 9. Data Architecture

SQLite provides local persistent storage.

The primary data model includes:

| Data component | Purpose |
|---|---|
| Runs | Original proposals and processing traces |
| Resources | Registered simulated resources |
| Executions | Simulated execution results |
| Audit events | Persistent decision and runtime events |
| Agent execution | Stage-level execution information |
| Intent | Intent classification projections |
| Context | Context assessment projections |
| Threat and causal relationships | Causal assessment evidence |
| Policy and decisions | Governance configurations and dispositions |
| Approvals | Human review records |
| Model evaluation | Evaluation results |
| Configuration | Versioned system configuration |

Schema version 1 introduced resources, executions and audit events.

Schema version 2 introduced additional relational projections for agent execution, intent, context, threat, causal relationships, policies, decisions, approvals, model evaluation and configuration.

Existing runs are backfilled during migration. Database transactions maintain consistency between original records and relational projections.

The research registry, queue, worker activity and causal studies initialize their own tables when used.

Further details are available in:

- [Research Registry](research-registry.md)
- [Advanced Runtime](advanced-runtime.md)

## 10. API Architecture

FastAPI exposes the application API and interactive API documentation.

The current request schemas are available through `/docs` when the backend is running.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check local process status |
| POST / GET | `/api/runs` | Evaluate or list runs |
| GET | `/api/runs/{id}` | Retrieve a run |
| POST | `/api/runs/{id}/review` | Record a pending review |
| POST / GET | `/api/resources` | Create or list resources |
| POST / GET | `/api/runs/{id}/execute` | Execute or retrieve an execution result |
| GET | `/api/runs/{id}/events` | Retrieve persistent events |
| POST | `/api/runs/{id}/explanation` | Generate a decision summary |
| POST | `/api/scenarios/compare` | Compare declared proposals |
| GET | `/api/evaluation` | Read and record evaluation results |
| GET | `/api/config` | Retrieve active configuration |

## 11. Deployment Architecture

The application supports local development and Docker Compose deployment.

The main components are:

- React frontend.
- FastAPI backend.
- SQLite persistent storage.
- Background worker.
- Optional research worker.

Docker Compose defines the containerized services and their dependencies.

The standard API health endpoint is:

```text
http://localhost:8000/api/health
```

The expected local simulation response is:

```json
{
  "status": "ok",
  "mode": "simulation"
}
```

## 12. Implementation and Validation

The implementation evolved through the following milestones:

1. Established the original API, dashboard and classifier baseline.
2. Added reproducible data splits, language identification and structured context.
3. Implemented timed orchestration, causal taxonomy and scenario comparisons.
4. Added the local action registry, review expiry and audit events.
5. Introduced schema migrations, relational projections and research workspaces.
6. Performed backend, frontend, build and container validation.

Recorded local validation:

| Validation | Result |
|---|---|
| Backend tests | 80 passed |
| Frontend tests | 3 passed |
| Frontend production build | Passed |
| Dependency consistency check | Passed |
| Frontend production dependency audit | 0 vulnerabilities |
| Docker Compose configuration | Passed |
| API health check | Passed |
| GitHub Actions | Passed |

These results represent recorded development validation, not independent certification.

## 13. System Boundaries and Limitations

SYNAPTIC-AI is a local research and simulation workbench.

Its current limitations are:

- It does not autonomously control external production systems.
- The default pipeline uses deterministic orchestration and a locally fitted classifier, not six independent LLM agents.
- Causal assessments depend on declared relationships and assumptions.
- Language and intent coverage are limited to the implemented scope.
- Large-scale independent multilingual benchmarking remains future work.
- Separate-host deployment and distributed cancellation have not been validated.
- Comprehensive independent security sign-off has not been established.

## 14. Future Architectural Enhancements

Potential improvements include:

- Expanded multilingual datasets and independent evaluation.
- Advanced causal inference and uncertainty estimation.
- More expressive policy and governance models.
- Improved decision explainability.
- Expanded audit visualization.
- Additional integrations with external AI systems under controlled permissions.
- Large-scale performance and security evaluation.

## 15. Conclusion

SYNAPTIC-AI demonstrates a modular approach to evaluating proposed AI actions through multilingual intent recognition, contextual assessment, causal analysis, policy-based governance, coordination and auditable decision workflows.

Its architecture combines these components into a reproducible simulation environment with human oversight, bounded local execution and persistent evidence.

The framework provides a foundation for further experimentation in responsible AI governance and multi-agent system safety.
