# Independent annotation protocol

## Candidate material

`research/independent_benchmark_template.csv` contains newly authored,
unlabeled candidate inputs. They are not independent human annotations or a
validated benchmark. The existing 102 examples remain unchanged. Replace or
supplement candidates with appropriately licensed, independently sourced
examples before making population-level claims.

The CSV columns are `example_id`, `input_text`, `language`,
`expected_intent`, `annotator_id`, `confidence`, `ambiguity_notes` and
`group_id`. Blank annotation fields are intentional. Language codes describe
the intended text language. Mixed codes outside Tamil-English are exploratory
and do not imply model support.

Group IDs provisionally group related candidate formulations across languages.
Review these groups before freezing the study. The 40 candidates are
researcher-authored prompts, and some intentionally lack a unique supported
intent.

## Collection

1. Freeze the candidate set and record its version, source, permission and
   grouping. Group translations and paraphrases together before splitting.
2. Give each annotator a separate copy and the guidelines. Obtain two
   independent judgments without model predictions or other labels.
3. Preserve original copies. Review agreement before adjudication. Have a
   third reviewer resolve disagreements using a separate copy. Retain
   unresolved and out-of-scope examples separately and report exclusions.
4. Freeze the adjudicated evaluation set. Do not tune the model, rules or
   thresholds against it. Keep related groups out of training and validation.
   Use a new held-out set after any tuning.

## Preparation and evaluation

Fill every row in each input copy with an expected intent, annotator ID and
confidence from 1 to 5. The preparation script rejects incomplete rows and
exact duplicates of bundled examples. It checks matching metadata across
copies. It cannot establish independence or detect all paraphrases.

From the project root, using the installed Python environment

~~~powershell
.\.venv\Scripts\python.exe scripts/prepare_annotation_csv.py annotator-a.csv annotator-b.csv --output study.jsonl --agreement agreement.json
~~~

The agreement report includes observed agreement and Cohen's kappa. Kappa
is unavailable when expected agreement is one. If labels disagree, supply
`--adjudication adjudicated.csv` with matching metadata and resolved labels.
The script writes no evaluation dataset while disagreements remain. Use new
output paths when rerunning. Keep ambiguous exclusions and the rationale
in a separate study record.

Evaluate the frozen, adjudicated dataset with the existing evaluator

~~~powershell
.\.venv\Scripts\python.exe scripts/evaluate_external.py study.jsonl --source "Study version and provenance" --output evaluation.json
~~~

The report contains accuracy, per-class precision, recall and F1, macro F1,
confusion matrices, per-language metrics and group bootstrap accuracy intervals.
The evaluator checks exact duplicates against the bundled corpus. Review
near duplicates and related sources manually. Do not interpret the report as
independent validation until actual human annotations and provenance exist.

On macOS or Linux use `.venv/bin/python` in place of the PowerShell interpreter.
