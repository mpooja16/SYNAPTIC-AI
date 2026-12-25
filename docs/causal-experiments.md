# Causal experiments

Open **Causal experiments** in the local dashboard. Select a scenario, sample size and random seed, then run the experiment. The result shows exact intervention probabilities, population association, sampled association and a randomized estimate.

Each scenario is an explicitly authored binary structural causal model (SCM). Nodes are evaluated in topological order using independent random draws and conditional probability tables. Exact inference enumerates the joint distribution. An intervention fixes the review variable and removes its original probability factor. The effect is the delay probability with review minus that without review. The randomized estimate draws the requested sample count separately for each intervention arm. The observational sample uses the same count without intervention.

The null scenario demonstrates confounding, the mediated scenario demonstrates an indirect effect, and the confounded scenario combines direct effect and confounding. These models are teaching assumptions. The application does not infer causal graphs or establish real-world effects from data. Experiments are computed on demand and are not persisted as governance runs.

## Reproduce

From the workspace root on Windows:

~~~powershell
.\.venv\Scripts\python.exe scripts/evaluate_causal.py
.\.venv\Scripts\python.exe -m pytest backend/tests/test_causal_lab.py -q
~~~

The script writes `reports/causal-evaluation.json` with model tables, results and mean absolute errors against the exact model effect. The small scenario set and single seed are illustrative. Wider simulation studies and empirical validation remain necessary.

## API

Use `GET /api/causal/experiments` to list scenarios. Use `POST /api/causal/experiment` with a JSON body such as `{"scenario":"null","samples":5000,"seed":42}`. Samples range from 100 to 50,000. Unknown scenarios and invalid parameters return HTTP 422.
