# Engineering inventory

## Research objective

SYNAPTIC-AI studies how an AI action proposal can be evaluated using language evidence, context, declared causal assumptions and explicit policy. The research gap is the difficulty of tracing a decision across these inputs. The prototype records structured evidence and keeps execution within a local simulation.

## Feature inventory

| Area | Status | Implementation and boundary |
| --- | --- | --- |
| Six-agent workflow | COMPLETE | Intent, context, causal, governance, coordination and audit stages exchange typed outputs. Failures escalate. |
| Multilingual intent | PARTIALLY IMPLEMENTED | Character and word Naive Bayes, language identification, temperature scaling, lexical novelty and clause predictions. Small bundled training corpus. |
| Context reasoning | PARTIALLY IMPLEMENTED | Declared action scope, resource existence, prerequisites and consistency. User authority and resource access are unverified. |
| Causal assessment | COMPLETE | Declared graph validation, reachability, path exposure, provenance and assumptions. Exposure is a scenario heuristic. |
| Causal studies | COMPLETE | User-configured binary models, hypothesis, baseline, simulation, history, graph and JSON export. Results depend on the supplied model. |
| Governance | COMPLETE for simulation | Allow, deny, review and escalate with policy precedence and recorded reasons. No external authorization source. |
| Human review | PARTIALLY IMPLEMENTED | Persisted decisions, expiry and duplicate prevention. Reviewer names are self-reported. |
| Worker queue | COMPLETE for local research | Persistent jobs, retries, leases, duplicate handling and optional remote research workers. |
| Operations monitor | COMPLETE for local research | Worker recency, queue depth, job status, agent duration and failure counts. |
| Dashboard | COMPLETE for implemented modules | Integrated workspaces, forms, evidence, reports and responsive navigation. |
| Benchmark registry | COMPLETE | Versioned datasets, scenario sets, frozen-model baselines, per-class metrics, calibration, repeated decisions and JSON exports. |
| Independent research | PARTIALLY IMPLEMENTED | MASSIVE stress tests and exploratory LaLonde analysis. Independent in-domain annotations remain needed. |
| Persistence | COMPLETE for local research | SQLite migrations, transactional runs, review history, saved studies and benchmark reports. |
| Cybersecurity evaluation and identity verification | MISSING | Outside the supported work in this session. No cybersecurity assessment was performed. |
| Production deployment | PARTIALLY IMPLEMENTED | Local compiled build and API smoke tested. Docker and separate-host deployment remain unverified. |
| Accessibility | PARTIALLY IMPLEMENTED | Keyboard tests and automated axe checks. Manual assistive-technology review remains needed. |

## Agent responsibilities

The intent stage estimates supported labels and emits clause evidence. Context compares the proposed action with declared scope, prerequisites and local resource state. The causal stage traverses the supplied graph and calculates scenario exposure. Governance applies versioned rules. Coordination returns the disposition. Audit records the evidence sequence. A failed stage causes escalation and later stages are skipped.

## Methods and evidence

The bundled classifier uses smoothed character and word counts. Temperature is selected on validation data. The word-only and majority baselines use the training split. Dataset registration rejects normalized duplicates, bundled test overlap and groups spanning splits. Dataset provenance is supplied by the researcher. Benchmark test results do not establish independence.

Binary causal studies enumerate the specified joint distribution under interventions and compare seeded samples. Observational estimates require additional assumptions described in [causal experiments](causal-experiments.md) and [independent validation](independent-validation.md).

## Future research

Collect independently annotated in-domain multilingual examples, evaluate novel paraphrases, compare causal estimates with defensible study designs and validate distributed operation on separate hosts.
