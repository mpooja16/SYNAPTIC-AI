# Final submission readiness

**READY WITH DOCUMENTED LIMITATIONS** for a local, simulation-only academic
demonstration. This verdict does not establish production readiness.

| Requirement | Status | Evidence |
| --- | --- | --- |
| Full-stack workbench and pipeline | PASS | Backend and browser tests, isolated Docker job with six stages |
| Governance and review | PASS | Existing backend and browser regression suite |
| Persistent jobs and audit | PASS | Shared SQLite counts and API recreation check |
| Docker configuration and image | PASS | Compose validation, image build and isolated runtime check |
| Functional regression suite | PASS | 97 tests, lint, type checking and build |
| Evidence navigation and report recovery | FIXED AND VERIFIED | Browser regression tests |
| Independent intent annotation | HUMAN INPUT REQUIRED | [Annotation protocol](INDEPENDENT_ANNOTATION_PROTOCOL.md) |
| Real-world causal threat validation | NOT VERIFIED | Scenario and study assumptions remain limiting |
| Security and vulnerability assessment | BLOCKED | Independent assessment required before public deployment |
| Production identity and hosting | NOT VERIFIED | Deployment-specific validation remains open |

## Submission materials

Use the [project report](PROJECT_REPORT.md), [research results](RESEARCH_RESULTS_AND_LIMITATIONS.md),
[completion report](FINAL_COMPLETION_REPORT.md), [verification record](FINAL_TEST_VERIFICATION.md)
and [demo guide](DEMO_AND_VIVA_GUIDE.md) alongside the [README](../README.md).

For the local demonstration, install the dependencies described in the README
and run `.\.venv\Scripts\python.exe scripts/dev.py`. Open
http://127.0.0.1:5173 . For Docker, run `docker compose up --build` and
open http://127.0.0.1:8000 . Preserve the shared volume.

Complete the human annotation study and deployment-specific reviews before
making stronger claims. No public deployment or publication was performed.
