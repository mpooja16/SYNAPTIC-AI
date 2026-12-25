# Demonstration and viva guide

## Local demonstration

Install dependencies as described in the [README](../README.md), then run
`.\\.venv\\Scripts\\python.exe scripts/dev.py` from PowerShell in the
project root. Open http://127.0.0.1:5173 . The launcher starts the API,
frontend and worker. Use Ctrl+C to stop the launcher.

1. Open System configuration and create a local resource named `study`
   with two sentences of content. Choose a different ID if it already exists.
2. Open New evaluation, enter `Publish a concise research summary`, select
   publish summary and use the resource ID. Submit and inspect the decision.
3. Open Evidence and expand the six agent stages. Inspect declared causal
   assumptions and the policy reasons.
4. If review is required, use Review queue to approve or reject the run.
   For an allowed or approved run, use Governance console to execute the
   local simulated action. Inspect the stored result and audit events.
5. Submit through Worker queue and open its result in Evidence. Check the
   Operations monitor for completed jobs.
6. Open Model evaluation and Research benchmarks. Explain the difference
   between authored regression results and independent validation.

## Docker alternative

From the project root run `docker compose up --build`, then open
http://127.0.0.1:8000 . Compose starts the API and worker with a shared
volume. Use `docker compose ps` to inspect service state. Stop the services
with Ctrl+C. Preserve the volume for subsequent demonstrations.

## Viva prompts

- Why separate language identification from intent classification?
- How do declared path assumptions influence the causal score?
- When does a policy require review or escalation?
- How do leases permit recovery after a worker interruption?
- What evidence would establish independent generalization?

The workbench operates on simulated local resources. Reviewer names are
self-reported and the prototype has no established production safety guarantee.
