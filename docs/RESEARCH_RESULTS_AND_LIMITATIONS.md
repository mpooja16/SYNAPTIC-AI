# Research results and limitations

## Recorded measurements

The authored intent dataset has 66 training, 18 validation and 18 test
examples. The recorded character-and-word model scored 18/18 on the test
split, compared with 17/18 for word-only and 6/18 for the majority baseline.
The exploratory English cue rule scored 9/18. These tiny authored splits do
not establish generalization. The independent annotation template contains
unlabeled candidates and supplies no independent accuracy estimate.

The recorded language-profile evaluation used 500 official MASSIVE test
utterances per locale. English accuracy was 92.2%, Spanish 94.6% and French
94.2%. These are language identification measurements. They do not measure
the project's intent taxonomy. Parallel translations can share templates.

Eight authored governance fixtures matched their expected decisions. The
fixtures cover two allow, two deny, three review and one escalate decisions.
Agreement with authored policies does not establish real-world safety.

The recorded synthetic causal study used 30 trials with 500 observations
and seed 42. Unadjusted RMSE was 0.3729 and adjusted RMSE 0.0613, with
conditional interval coverage of 26/30. The NSW/LaLonde comparison used
445 experimental and 614 observational records. The recorded observational
standardized difference was 0.0087, with a conditional interval of roughly
[-0.0736, 0.0786]. The experimental unadjusted difference was 0.1106.
The samples may share treated participants.

## Interpretation

Scenario path scores rely on supplied probabilities and impacts. Overlapping
paths may double count. Structural interventions depend on the specified
model. Limited adjustment cannot rule out unmeasured confounding. Neither
study validates actual threat predictions. The small number of synthetic
trials limits conclusions about interval coverage.

## Reproduction and outstanding work

See [research validation](research-validation-2026.md) for dataset attribution,
commands and expected files. See [annotation protocol](INDEPENDENT_ANNOTATION_PROTOCOL.md)
for independent labeling and leakage controls. Collect independent human
labels before reporting independent intent metrics. See
[experiment plan](RESEARCH_EXPERIMENT_PLAN.md) for further study design.
