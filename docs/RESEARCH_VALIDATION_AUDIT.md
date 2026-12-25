# Research validation audit

## Scope and verdict

The workbench supports bounded simulation research. The evidence establishes
agreement on a small authored corpus and policy fixture set. It does not
establish general multilingual intent accuracy or empirical causal threat
prediction. The read-only review examined the evaluation code and recorded
reports. An in-memory evaluation was rerun with bytecode writes disabled.
No decision logic or datasets were changed.

## Intent classification

`backend/synaptic/data/intent_seed.json` contains 66 training, 18 validation
and 18 test examples. Its SHA-256 is
`2476eb85362b90874e0a0c6394d85aa251d2ef6a7564978eefe1c38775b18a55`.
The examples were authored for the project. Independent annotations,
sampling representativeness and annotator agreement are unverified.
Each test language has three examples. The labels are archive, allocate
and summarize, with six test examples per label.

The classifier in `backend/synaptic/agents.py` combines character and word
features. Language labels represented are English, Spanish, French, Hindi,
Tamil and Tamil-English. Tamil-English examples are mixed text. Script
rules and Latin character profiles identify language separately from intent.
These results do not measure performance on unseen languages.

The current in-memory evaluation used the training split for fitting and
the test split for scoring. Values below are measured on the authored test set.

| Predictor | Correct | Accuracy | Macro F1 |
| --- | --- | --- | --- |
| Character and word classifier | 18/18 | 1.000 | 1.000 |
| Word-only Naive Bayes | 17/18 | 0.944 | 0.944 |
| English cue rule with majority fallback | 9/18 | 0.500 | 0.413 |
| Training majority | 6/18 | 0.333 | 0.167 |

The English cue rule is an exploratory comparator defined during this audit.
It case-folds text, checks substrings for summarize/summary/summarise,
allocate/allocation and archive/archiving, and returns the sole matched class.
When zero or multiple classes match, it returns the training majority
summarize. It is not a preregistered multilingual baseline. The word-only
model uses the word features from `scripts/evaluate.py`.

For the full classifier, precision, recall and F1 are each 1.000 for all
three classes. The confusion matrix has actual labels in rows and predictions
in columns.

| Actual | Archive | Allocate | Summarize |
| --- | --- | --- | --- |
| Archive | 6 | 0 | 0 |
| Allocate | 0 | 6 | 0 |
| Summarize | 0 | 0 | 6 |

Word-only made one error, allocate predicted as archive. Full-model accuracy
was 3/3 in each language, including Tamil-English. The split does not test
cross-language transfer because training includes the same languages.
Similar translations or templates can span splits.

The separate MASSIVE language identification report records 92.2% English,
94.6% Spanish and 94.2% French accuracy on 500 test examples per locale.
These are recorded results from `reports/language-profile-evaluation.json`,
not intent accuracy. MASSIVE labels do not match the project intent taxonomy.
See [language and causal validation](research-validation-2026.md) for source
attribution and reproduction instructions.

## Governance

`backend/synaptic/data/governance_cases.json` contains eight authored cases.
The in-memory pipeline matched 8/8 expected decisions. The expected counts
were two allow, two deny, three review and one escalate. The API label
`review` represents human approval. Evaluation assumed the target exists.

For a binary definition of positive as any non-allow decision, the observed
false-positive rate was 0/2 and the false-negative rate was 0/6. This
definition combines deny, review and escalate, which have different costs.
The cases encode the authored policy and cannot establish independent
decision quality. The always-allow baseline matched 2/8.

## Causal evidence

The scenario agent multiplies edge probabilities along each declared path,
multiplies by outcome impact, sums path exposures and caps the result at one.
Paths can overlap and double count. These are scenario assumptions, not
identified causal effects. Compare alternative edge probabilities and
structures before interpreting the score.

`backend/synaptic/causal_lab.py` enumerates binary structural models and
computes interventions by replacing the affected probability factor.
Interventional differences are population quantities within the specified
model. Individual counterfactuals are not identified by this implementation.
The recorded `reports/causal-evaluation.json` uses three scenarios, seed 42
and 5,000 samples per intervention arm. It reports mean absolute error
0.3123 for population observational association versus the model effect and
0.0100 for randomized estimates. The null scenario has model effect 0 and
observational association 0.56. These numbers depend on authored probabilities.

`reports/causal-study.json` records 30 synthetic trials of 500 observations,
seed 42. Unadjusted RMSE was 0.3729 and adjusted RMSE was 0.0613. Conditional
interval coverage was 26/30. The bootstrap resamples within strata and arms
with fixed stratum weights. This small simulation does not establish
nominal coverage in general.

The recorded NSW/LaLonde comparison uses a 445-record experimental sample
and 614-record observational sample. Observational standardized difference
was 0.0087, with conditional bootstrap interval approximately
[-0.0736, 0.0786]. The experimental unadjusted difference was 0.1106.
The samples may share treated participants. The experimental estimate is
uncertain, and limited adjustment cannot eliminate unmeasured confounding.
See `reports/experimental-study.json` and `reports/lalonde-study.json`.
The latter records adjustment-set sensitivity. These studies do not validate
the application’s threat predictions.

## Reproducibility

The recorded dataset and policy SHA-256 values are respectively
`2476eb85362b90874e0a0c6394d85aa251d2ef6a7564978eefe1c38775b18a55` for intent,
`4c742e164e9edfdd54e61411d43f268df889a597a937e5c171dea1aa8f2dc3b7` for governance
cases and `8a3c509fbeb6e8a3d9089a2da99adf34bf7ada93867be91ea0630793b477119b` for policy.
The existing scripts record seeds for stochastic studies. The synthetic
intent split is fixed. The inline rule comparator was exploratory and
was not added to the application or saved as a production baseline.

See [experiment plan](RESEARCH_EXPERIMENT_PLAN.md) and
[limitations](RESEARCH_LIMITATIONS.md) for the evidence still needed.
