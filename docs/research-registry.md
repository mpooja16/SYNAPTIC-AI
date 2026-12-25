# Research registry and saved studies

## Benchmark registry

Open Research benchmarks to register a dataset or scenario set. Assets are immutable snapshots with content digests. Register a new version to change a dataset. Dataset examples require text, intent, language, group_id and split. Supported intents are summarize, allocate and archive. Splits are train, validation and test. The registry rejects duplicate normalized text, test overlap with bundled examples and groups spanning splits.

Evaluation uses the frozen bundled model, a word-only baseline and a majority baseline. Only the supplied test split is scored. The supplied train and validation rows do not retrain the model. Reports include per-class precision, recall, F1, confusion matrices, calibration and per-language metrics. Scenario sets compare expected decisions with repeated local evaluations and report consistency, latency and failed agents. Results are saved and exportable as JSON.

## Causal studies

Open Causal experiments to edit a hypothesis, binary nodes, conditional probability tables, treatment, outcome, baseline, intervention, sample count and seed. Nodes must be topologically ordered. The model supports up to ten nodes and five parents per node. Saving computes exact intervention risks and seeded simulation estimates, then records the configuration and results in SQLite. The study graph and JSON export are available from history.

## API

| Method | Path |
| --- | --- |
| POST | /api/research/datasets |
| POST | /api/research/scenarios |
| GET | /api/research/assets |
| POST | /api/research/assets/{id}/run |
| GET | /api/research/runs |
| GET | /api/research/runs/{id}/export |
| POST / GET | /api/causal/studies |
| GET | /api/causal/studies/{id} |
| GET | /api/causal/studies/{id}/export |
| GET | /api/operations |

FastAPI exposes request schemas at /docs. Asset provenance is supplied by the researcher. The software cannot establish independent annotation or causal validity.
