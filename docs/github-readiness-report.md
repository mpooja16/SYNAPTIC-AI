# GitHub publication readiness

## Scope

The file-layout review inspected directory layout, ignore rules, archive entries and README installation instructions. The follow-up added ignore rules for generated development artifacts and SQLite companion files. No application functionality was changed. No files were deleted, Git was not initialized, and no commits or pushes were made.

Environment files were identified by name only. Credential contents and secret exposure were not assessed. No secret scan of source, documentation, logs, configuration or archive contents was performed. Publication clearance for those items remains outstanding.

## Include

| Material | Paths |
| --- | --- |
| Backend source and data | `backend/synaptic/` including migrations, policy, taxonomy, training examples and language profiles |
| Backend tests and dependencies | `backend/tests/`, `backend/requirements.txt`, `pytest.ini` |
| Frontend source and tests | `frontend/src/`, `frontend/tests/`, `frontend/e2e/`, `frontend/public/`, `frontend/index.html` |
| Frontend configuration | `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/playwright.config.mjs`, `frontend/eslint.config.mjs` |
| Development and research tools | `scripts/*.py` |
| Documentation and automation | `README.md`, `docs/*.md`, `.github/workflows/validation.yml` |
| Deployment templates | `Dockerfile`, `compose.yaml`, `.dockerignore` |
| Project configuration | `.gitignore`, `.env.example` as a template subject to independent content review |
| Curated aggregate reports | `reports/causal-evaluation.json`, `causal-study.json`, `experimental-study.json`, `governance-evaluation.json`, `intent-evaluation.json`, `lalonde-study.json`, `language-profile-evaluation.json`, `massive-ood.json`, `ood-study.json` |

The archive script uses explicit root files, named reports and selected source suffixes. Review new files added within those source directories before release.

## Exclude

| Material | Observed paths or patterns |
| --- | --- |
| Local environment values | `.env` and any local `.env.*` variants other than the intended template |
| Installed dependencies | `.venv/`, `frontend/node_modules/` |
| Build output | `frontend/dist/`, `frontend/tsconfig.tsbuildinfo` |
| Caches | `.cache/`, `.pytest_cache/`, `backend/.pytest_cache/`, `**/__pycache__/`, `*.pyc` |
| Runtime data | `backend/data/synaptic.sqlite3`, other local SQLite files and associated journal files |
| Logs | All `*.log`, including backend, frontend, build, install, browser and smoke logs |
| Test output | `test-results/`, `frontend/test-results/`, Playwright reports, `reports/playwright.xml`, `reports/pytest.xml` |
| Distribution artifact | `SYNAPTIC-AI-source.zip` and other generated ZIPs |

Keep generated datasets and downloaded archives in the local cache. The curated reports above are intentional project deliverables.

## Ignore rules

The current `.gitignore` covers the observed environment directory, frontend dependencies and build, Python caches, logs, `.env`, SQLite database files, ZIPs and the observed test XML outputs. It explicitly excludes `.cache/`.

The follow-up added patterns for SQLite journal, WAL and shared-memory companions, nested Node dependencies and build directories, additional Python caches and coverage output. Environment variant rules were left unchanged. The current rule covers `.env` and does not cover all `.env.*` variants. The requested environment exclusion change remains outstanding.

Ignore rules do not remove files that may already be tracked. No Git history or index was examined.

## Source ZIP

The existing `SYNAPTIC-AI-source.zip` contains 127 entries. Its ZIP integrity check passed. The entry list matched the current packaging selection, with no missing or unexpected paths and no file-size differences in compared files. The environment template was compared by name only.

The ZIP contains `.env.example` as its only environment-named entry. No dependency directories, build directories, caches, databases, logs, test XML or nested ZIPs appeared in its entry list. This is a file inventory check. It does not establish that the contents are free of sensitive information.

This report and the ignore rules were updated after the archive was created. The archive retains the earlier versions. Regeneration was not performed.

## README and installation

The README identifies Python 3.12, Node.js 22.13 or newer and npm. It gives PowerShell commands to create the virtual environment, install Python dependencies, run `npm.cmd ci`, and launch `scripts/dev.py`. It also lists local URLs, a demonstration workflow, verification commands and configuration behavior. It notes the macOS/Linux command equivalents and the Chrome requirement for browser tests.

The instructions were reviewed for presence and consistency with the listed project files. No installation or application execution was performed during this read-only review.

## Publication disposition

**NOT READY FOR GITHUB.** The environment-variant exclusions remain incomplete. Secret exposure in the workspace and archive remains unassessed, and the archive predates the latest report and ignore rules. An authorized independent reviewer should complete the outstanding content review before publication. No publication actions were taken.
