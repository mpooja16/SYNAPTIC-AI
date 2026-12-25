# Research methodology

## Problem statement

A multi-agent application needs to interpret short multilingual proposals and record why a simulated action was allowed, blocked, sent for review or escalated. This workbench studies the consistency of a bounded workflow with declared context and causal assumptions.

## Objectives

- Measure intent classification on held-out synthetic examples, including Tamil and Tamil-English.
- Compare the character-and-word classifier with word-only and majority baselines.
- Check that governance decisions and agent traces match declared scenarios.
- Measure local processing cost and demonstrate a persisted, simulated action lifecycle.

## Dataset

`backend/synaptic/data/intent_seed.json` contains 66 training, 18 validation and 18 test examples. Labels cover three intents in English, Spanish, French, Hindi, Tamil and Tamil-English. The examples were authored for this project. They do not represent a population sample.

The evaluator rejects normalized exact duplicates and fits models only on the training split. Similar translations and templates can still cross splits. Future work should group related examples before splitting and use independent annotation.

## Method

The intent model counts character n-grams and words with additive smoothing. Tempered log likelihoods are normalized into scores. Language identification combines script rules with MASSIVE-trained Latin character profiles. See [language and causal validation](research-validation-2026.md) for held-out results. Entity extraction uses a small lexicon. Similarity uses lexical cosine and cosine in the predicted intent distribution. Temperature scaling is fitted on validation data. Its reliability remains unvalidated beyond this small sample.

The context agent compares the declared action, previous action, scope, prerequisites and predicted intent. The causal agent traverses a supplied acyclic graph. A path contribution is the product of edge probabilities and outcome impact. Contributions are summed and capped at one. Shared paths can double count. Comparing two graphs explores changed assumptions and does not identify causal effects.

## Evaluation

Run `python scripts/evaluate.py` from the root using the project virtual environment. It reports accuracy, per-class precision, recall and F1, macro F1, confusion matrices, per-language results, language identification errors and misclassified examples. The full model is compared with word-only and majority baselines.

Run `python scripts/evaluate_governance.py` to evaluate eight declared scenarios against an always-allow baseline and measure trace completeness. Its local timing includes tracing overhead. Machine load affects timing.

## Observed results

The held-out test set contained 18 examples. The full classifier achieved accuracy and macro F1 of 1.000. The word-only baseline achieved 0.944 for both, and the majority baseline achieved accuracy 0.333 and macro F1 0.167. These are synthetic results. See the JSON reports for matrices and per-language counts.

The eight governance scenarios matched their expected decisions. The always-allow baseline matched two of eight. This measures consistency with the authored policy examples.

## References

- Manning, Raghavan and Schütze, *Introduction to Information Retrieval*, chapter 13, 2008. [Text classification and Naive Bayes](https://nlp.stanford.edu/IR-book/html/htmledition/text-classification-and-naive-bayes-1.html).
- Pearl, J., *Causal inference in statistics: An overview*, 2009. [Publication](https://escholarship.org/uc/item/1kd1m111). The workbench uses declared paths and does not implement causal identification.
- [scikit-learn metrics documentation](https://scikit-learn.org/stable/modules/model_evaluation.html) describes the classification metrics used for comparison. The project implements its own metric calculations.

## Limitations and future work

The bundled corpus is small and synthetic. High scores may reflect repeated wording. Language detection and entity extraction are limited heuristics. The path exposure calculation has no empirical causal identification. Separate observational tools provide conditional bootstrap intervals under explicit assumptions. The MASSIVE stress test uses different intent labels, and the LaLonde study is exploratory. See [independent validation](independent-validation.md). Reviewers are self-reported. The runtime supports local workers and an optional remote research protocol. Independent in-domain data and stronger study designs remain necessary.

## Confidence calibration

The classifier first produces normalized class scores p. Temperature scaling computes q_i = exp(log(p_i)/T) divided by the sum of exp(log(p_j)/T). The temperature is selected from 0.75, 1, 1.5, 2 and 3 by minimizing negative log likelihood on the validation split. The test split is reserved for reporting.

The selected temperature was 0.75 in the current run. On the 18 synthetic test examples, both raw and scaled scores were already extremely confident. The reported negative log likelihood was approximately 0.000020 before scaling and 0.000001 after scaling. This small sample cannot establish calibration in practice.

The report includes multiclass Brier score, negative log likelihood and expected calibration error using five equal-width confidence bins. Empty bins contribute zero. The dashboard displays these metrics alongside the classification results.

## Causal and context evidence

The engine checks graph structure, limits traversal size and reports unreachable edges and outcomes. An optional edge note records the caller's explanation. Every edge remains labeled user-declared. Structural checks cannot verify that a cause actually produces an effect.

The API checks resource existence in the local database. Context evidence also records missing prerequisites, previous-action differences and intent agreement. Offline scenario evaluation explicitly assumes the fixture resource exists. The policy prioritizes denial, then escalation, then review and allow.

## Stage timing

Each stage runs through a bounded worker pool with a configurable wait deadline. Timeouts and invalid outputs produce an escalation and a trace. Python cannot forcibly stop a running thread, so a timed-out operation may continue in the background. This design suits the bounded local prototype and needs further work for independent services.
