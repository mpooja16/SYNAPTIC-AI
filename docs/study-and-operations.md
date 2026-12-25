# Study preparation and operations

## Independent annotation

Collect in-domain examples with permission. Have two annotators independently label the same items. Each JSONL row contains `id`, `text`, `language`, `group_id` and `intent`. Valid intents are summarize, allocate and archive. Use a shared group ID for related examples or translations.

~~~powershell
.\.venv\Scripts\python.exe scripts/prepare_study.py annotator-a.jsonl annotator-b.jsonl --output study.jsonl --report agreement.json
~~~

The command reports agreement and Cohen's kappa. Disagreements require an adjudication file with the same row metadata and final intent. Pass it with `--adjudication adjudicated.jsonl`. The command refuses to write the evaluation dataset while disagreements remain unresolved.

~~~powershell
.\.venv\Scripts\python.exe scripts/evaluate_external.py study.jsonl --source "Study name and version"
~~~

Keep the study independent of training and threshold selection. The tool cannot establish annotator independence or dataset provenance.

## Remote acceptance

With a research coordinator and remote worker running, execute:

~~~powershell
.\.venv\Scripts\python.exe scripts/remote_acceptance.py --coordinator http://127.0.0.1:8000
~~~

The script submits one evaluation and checks the persisted origin event. Run it against the intended coordinator while the remote worker is on the second host. The automated suite verifies the protocol on one host.

## Database backup

~~~powershell
.\.venv\Scripts\python.exe scripts/backup_database.py backend/data/synaptic.sqlite3 backups/research-copy.sqlite3
~~~

Use the actual database path when `SYNAPTIC_DB` is set. The SQLite online backup API creates a consistent copy and checks its integrity. The destination must not already exist.

## Accessibility

The browser suite runs axe checks on eight primary workspaces using WCAG 2.0, 2.1 and 2.2 tags. It also checks keyboard navigation and focus. Automated checks cover only a subset of accessibility requirements. Screen-reader testing remains necessary.
