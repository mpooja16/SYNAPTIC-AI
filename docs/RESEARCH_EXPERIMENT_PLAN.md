# Research experiment plan

## Priority 1 · Independent intent evaluation

1. Define the three intent classes and an out-of-scope category in an
   annotation guide. Specify how to handle mixed and ambiguous requests.
2. Collect consented, appropriately licensed examples across English,
   Spanish, French, Hindi, Tamil and Tamil-English. Include code switching,
   paraphrases, varied scripts and realistic out-of-domain inputs.
3. Have two annotators label independently. Record agreement, disagreements
   and adjudication. Keep related translations and paraphrases in one group.
4. Freeze the model, thresholds, class mapping and evaluation protocol before
   examining the test labels. Split by group and source. Report counts by
   language and class, accuracy, precision, recall, F1, confusion matrices,
   abstention or out-of-scope behavior, and calibration.
5. Compare the frozen character-and-word model, word-only model, training
   majority and preregistered multilingual rules on the same examples.
   Use group bootstrap intervals and paired differences where sample sizes
   support them. Report uncertainty and errors by language.

The existing preparation and evaluation tools are documented in
`docs/study-and-operations.md` and `scripts/evaluate_external.py`.
They cannot establish annotator independence. Determine target sample sizes
from the desired interval width and expected class prevalence before collection.

## Priority 2 · Governance evaluation

1. Build independently reviewed scenarios spanning allow, deny, review and
   escalate, including boundary values, missing prerequisites and ambiguity.
2. Define the positive class and costs in advance. Report the four-class
   confusion matrix and per-class precision, recall and F1. Separately report
   false-positive and false-negative rates for the chosen binary decision.
3. Compare the pipeline with always-allow and a fixed policy-only baseline.
   Hold scenario evidence constant and document disagreements. Report results
   by scenario type and uncertainty using independent scenario groups.
4. Check policy branch coverage and threshold boundaries against the
   independent labels. Keep policy consistency distinct from decision quality.

## Priority 3 · Causal evaluation

1. State the treatment, outcome, population, graph and estimand before data
   collection. Document confounders, overlap and measurement assumptions.
2. Use synthetic models with known effects to test null, mediated and
   confounded cases across preregistered seeds and sample sizes. Report bias,
   RMSE, interval coverage, failure rates and Monte Carlo uncertainty.
3. Vary edge probabilities, impacts, graph structure and shared paths.
   Quantify how rankings and governance decisions change. Treat path scores
   as scenario exposure, not identified causal effects.
4. For real studies, compare defensible adjustment sets, balance and overlap.
   Evaluate unmeasured-confounding sensitivity and uncertainty. Use randomized
   evidence where appropriate and describe any remaining identification limits.

## Priority 4 · Reproducibility

Record dataset versions and hashes, group splits, code revision when available,
policy version and hash, seeds, dependency versions, environment and commands.
Archive aggregate results and the preregistered protocol. Keep test labels
separate from training and threshold selection. Rerun the frozen protocol
on an independent sample before making generalization claims.

These are proposed experiments. No new annotations, causal estimates,
significance tests or production features are asserted by this plan.
