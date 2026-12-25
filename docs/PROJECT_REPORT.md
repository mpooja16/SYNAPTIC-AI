# SYNAPTIC-AI project report

## Abstract

SYNAPTIC-AI is a local research workbench for examining multilingual action
proposals and governing simulated resource changes. It records the reasoning
stages, decisions and subsequent review or execution evidence in SQLite.
The project demonstrates a reproducible workflow for bounded scenarios. Its
authored examples do not establish real-world threat prediction accuracy.

## Problem and objectives

An action proposal can combine ambiguous language, incomplete context and
uncertain downstream consequences. A useful research interface must expose
those assumptions and preserve the decision record. The objectives are to
classify intent across supported inputs, inspect declared causal paths, apply
explicit policies, route decisions for review and retain evidence.

## Existing approach and proposed system

A single rule or opaque classification can be difficult to inspect when a
decision is disputed. SYNAPTIC-AI separates intent, context, causal assessment,
governance, coordination and audit into named stages. The dashboard displays
their outputs and supports local review. This is a prototype comparison of
design approaches and is not a measured comparison with deployed products.

## Architecture and technology

React, TypeScript and Vite provide the workbench. FastAPI and Pydantic handle
requests and validation. The backend communicates stage outputs through
structured models. SQLite stores runs, jobs, reviews, resources and events.
A separate Python worker processes queued evaluations using leases. Docker
Compose runs the API and worker with a shared persistent volume.

The local action registry changes simulated resources. Decisions and review
state constrain execution. The optional remote research worker and summary
adapter are separate from the default local workflow.

## Methodology and implementation

An authored intent corpus supplies fixed training, validation and test splits.
The classifier uses word and character features. Language identification is a
separate step. The scenario causal stage combines declared path probabilities
and impacts. The causal lab additionally evaluates specified structural
models under interventions. Governance applies policy thresholds and
prerequisite checks. The audit stage records the evidence used for the
decision and later events.

## Experimental setup and results

See [research validation](research-validation-2026.md) for data sources,
download and reproduction commands and [research results](RESEARCH_RESULTS_AND_LIMITATIONS.md)
for the interpretation of recorded measurements. The small authored intent
test set and governance fixtures are useful regression checks. Independent
human intent annotations remain outstanding. See
[test verification](FINAL_TEST_VERIFICATION.md) for actual software checks.

## Limitations and future work

Language identification results do not measure intent accuracy. The authored
intent split may contain similar wording across splits. Causal estimates
depend on graph and probability assumptions, and overlapping paths can be
double counted. Review identities are self-reported. Future work includes
independent annotation, representative evaluation, stronger causal study
designs, deployment-specific identity integration and independent security
assessment.

## Installation and demonstration

Follow the [README](../README.md) for installation and local execution.
Use Docker Compose as described in the README, and follow the
[demonstration guide](DEMO_AND_VIVA_GUIDE.md) for a repeatable simulation.
