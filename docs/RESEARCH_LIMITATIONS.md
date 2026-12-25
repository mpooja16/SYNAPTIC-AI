# Research limitations

## Data and language

The 102 intent examples were authored for the project. The test set contains
18 examples, three per language label. Translations and templates may be
related across splits. A perfect score on this sample provides weak evidence
about new sources or languages. Tamil-English is represented by a small
mixed-language category. Script rules cannot distinguish all languages that
share a script.

MASSIVE provides independent language identification and out-of-domain
stress evidence. Its intent taxonomy differs from the project labels.
It cannot validate project intent classification. No independent in-domain
annotation study was available in the reviewed evidence.

## Causal interpretation

The scenario score uses declared graph edges and impacts. Multiplying path
probabilities relies on the supplied assumptions. Summing overlapping paths
can double count outcomes, and capping the sum does not resolve that issue.
Structural validity does not demonstrate a real causal relationship.

The binary structural models compute intervention effects within specified
probability models. They do not establish individual counterfactuals or
validate application effects. The observational estimator assumes consistency,
positivity, independent observations and no unmeasured confounding given the
selected covariates. Its bootstrap intervals condition on the observed strata
and do not account for model misspecification or unmeasured confounding.
The NSW and LaLonde comparison is exploratory, with possible sample overlap.

## Governance

The eight governance fixtures were authored around the existing policy.
The observed zero false-positive and false-negative counts have denominators
of two and six under the binary non-allow definition. They cannot establish
real-world error rates. Review, denial and escalation have different costs.
Independent labels and boundary coverage are needed.

## Comparisons and uncertainty

The exploratory keyword rule was defined during this audit and favors English
phrasing. It is not a fair estimate of a tuned multilingual rule system.
The full and word-only classifiers were evaluated on the same small test set.
No statistical significance or generalization claim is supported.

The recorded causal simulation uses a few authored scenarios and the
conditional interval study has only 30 trials. Repeated seeds, broader model
families and independent studies remain necessary. See
[the audit](RESEARCH_VALIDATION_AUDIT.md) for measured results and
[the experiment plan](RESEARCH_EXPERIMENT_PLAN.md) for proposed work.
