# API reference

FastAPI exposes the interactive OpenAPI reference at http://127.0.0.1:8000/docs when the local server is running. The JSON schema is available at /openapi.json.

| Method | Path | Result |
| --- | --- | --- |
| GET | /api/health | Local process status |
| POST | /api/runs | Validate, evaluate and persist a proposal |
| GET | /api/runs | Latest 200 runs with current review status |
| GET | /api/runs/{id} | Stored proposal and agent trace |
| POST | /api/runs/{id}/review | Approve or reject a pending run |
| POST | /api/runs/{id}/execute | Apply a registered local transformation |
| GET | /api/runs/{id}/execution | Verified result, or null before execution |
| GET | /api/runs/{id}/events | Ordered persistent events |
| POST | /api/runs/{id}/explanation | Generate and record a decision summary |
| POST | /api/resources | Create a local resource |
| GET | /api/resources | List local resources |
| POST | /api/scenarios/compare | Compare two proposals without saving runs |
| GET | /api/evaluation | Read and record the saved intent report |
| GET | /api/config | Active policy configuration |
| POST / GET | /api/jobs | Submit or list evaluation jobs |
| GET | /api/jobs/{id} | Read job state and result reference |
| GET | /api/operations | Read worker, queue and agent metrics |
| GET / POST | /api/causal/studies | List or create saved causal studies |
| GET | /api/causal/studies/{id}/export | Export a saved study |
| POST | /api/research/datasets | Register a versioned dataset |
| POST | /api/research/scenarios | Register a scenario set |
| GET | /api/research/assets | List research assets |
| POST | /api/research/assets/{id}/run | Evaluate a research asset |
| GET | /api/research/runs | Read recent benchmark runs |
| GET | /api/research/runs/{id}/export | Export a benchmark report |

See [research registry](research-registry.md) for dataset and study semantics. The OpenAPI schema lists the optional remote worker endpoints.

## Proposal example

Create the target resource first with POST /api/resources using an id and content. Then submit a proposal.

~~~json
{
  "text": "Publish a concise research summary",
  "action": "publish_summary",
  "target_resource": "study",
  "edges": [
    {"source": "publish_summary", "target": "loss", "probability": 0.8,
     "evidence_note": "Scenario assumption"}
  ],
  "outcomes": [{"node": "loss", "impact": 0.5}]
}
~~~

The response contains the run ID, status, proposal and ordered messages. Each message has an agent name, state, duration and structured output. The causal relationship note is optional and remains user-declared evidence.

## Review and execution

POST a review with verdict approve or reject, reviewer and reason. A pending review expires after the configured pending interval. Expiry is recorded when the run is read, reviewed or execution is attempted. An approval expires after its separate interval when execution is attempted.

POST an empty JSON object to execute a permitted local run. The evaluated compute quantity is used. A repeated successful execution returns the stored result. Unknown runs return 404, invalid bodies return 422, and incompatible states return 409. Database failures return 503.

## Configuration

The policy file is loaded at startup. Increment its version after changing thresholds. The local resource lookup establishes existence only. Reviewer names and prerequisite declarations are supplied by the caller. This prototype does not establish independent identity or authorization.
