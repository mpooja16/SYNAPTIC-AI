# SYNAPTIC-AI

### Autonomous Multilingual Intent Reasoning, Causal Threat Detection and Safety Governance Framework for Multi-Agent AI Systems

<p align="center">

**A simulation-based AI governance framework for evaluating proposed actions through structured reasoning, policy enforcement and auditable decisions.**

</p>

---

## Overview

SYNAPTIC-AI is a modular AI governance framework designed to evaluate proposed AI actions before they are permitted to proceed.

It processes incoming requests through a six-stage reasoning and governance pipeline covering intent analysis, contextual evaluation, causal assessment, policy enforcement, coordination and audit generation.

The framework produces one of four governance decisions:

- **ALLOW** — The proposed action satisfies the configured governance rules.
- **DENY** — The proposed action violates a configured policy.
- **REQUIRE_HUMAN_APPROVAL** — Human review is required before proceeding.
- **ESCALATE** — The request requires further investigation.

SYNAPTIC-AI currently operates in a controlled simulation environment. It demonstrates structured AI governance and decision workflows without claiming autonomous control over external systems.

## Key Features

- Multilingual intent processing.
- Six-stage governance pipeline.
- Context-aware action evaluation.
- Causal assessment and risk analysis.
- Policy-based decision enforcement.
- Human approval workflow.
- Multi-agent action coordination simulation.
- Structured audit records and decision traceability.
- React-based interactive dashboard.
- FastAPI backend and Docker-based deployment.
- Automated backend and frontend testing.

## System Architecture

```mermaid
flowchart TD
    U["User Request / Proposed Action"]
    UI["React Frontend"]
    API["FastAPI Backend"]
    VAL["Input Validation"]

    I["1. Intent Analysis"]
    C["2. Context Analysis"]
    CA["3. Causal Assessment"]
    G["4. Governance Engine"]
    CO["5. Coordination"]
    AU["6. Audit & Evidence"]

    DEC{"Governance Decision"}
    AL["ALLOW"]
    DN["DENY"]
    HA["REQUIRE HUMAN APPROVAL"]
    ES["ESCALATE"]

    EX["Controlled Simulation Workflow"]
    VF["Verification"]
    DB[("SQLite Database")]
    WK["Background Worker"]

    U --> UI
    UI --> API
    API --> VAL
    VAL --> I
    I --> C
    C --> CA
    CA --> G
    G --> CO
    CO --> AU
    AU --> DEC

    DEC --> AL
    DEC --> DN
    DEC --> HA
    DEC --> ES

    AL --> EX
    HA --> EX
    EX --> VF
    VF --> DB
    DN --> DB
    ES --> DB
    AU --> DB

    DB --> API
    API --> UI
    WK <--> API
```

## Six-Stage Governance Pipeline

| Stage | Responsibility |
|---|---|
| 1. Intent | Identifies the requested intent |
| 2. Context | Evaluates available request context |
| 3. Causal | Performs structured causal assessment |
| 4. Governance | Applies configured policies and rules |
| 5. Coordination | Evaluates coordinated action decisions |
| 6. Audit | Records decisions and supporting evidence |

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| Containerization | Docker, Docker Compose |
| Testing | Pytest, frontend tests, Playwright |
| Version Control | Git, GitHub |
| CI | GitHub Actions |

## Project Structure

```text
SYNAPTIC-AI/
├── backend/
│   └── Backend services and governance logic
├── frontend/
│   └── React and TypeScript application
├── docs/
│   └── Architecture and technical documentation
├── research/
│   └── Research materials and evaluation resources
├── reports/
│   └── Validation and project reports
├── scripts/
│   └── Utility and verification scripts
├── .github/
│   └── GitHub Actions workflows
├── Dockerfile
├── compose.yaml
├── pytest.ini
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- Docker Desktop (for containerized execution)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/mpooja16/SYNAPTIC-AI.git
cd SYNAPTIC-AI
```

### 2. Backend setup

```bash
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies using the repository's dependency files and instructions.

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Docker execution

From the project root:

```bash
docker compose up -d --build
```

Check container status:

```bash
docker compose ps
```

### 5. Health verification

```bash
curl http://localhost:8000/api/health
```

Expected response:

```json
{
  "status": "ok",
  "mode": "simulation"
}
```

Refer to the project documentation for the exact backend and frontend development commands.

## Testing and Validation

The following local validation results were recorded:

| Validation | Result |
|---|---|
| Backend tests | 80 passed |
| Frontend tests | 3 passed |
| Frontend production build | Passed |
| Dependency check | Passed |
| Frontend production dependency audit | 0 vulnerabilities |
| Docker Compose configuration | Passed |
| API health check | Passed |
| GitHub Actions | Passed |

These results represent the recorded development validation, not an independent security certification.

## Scope and Limitations

- The system operates in a simulation environment.
- Governance decisions depend on configured rules and available input context.
- The causal assessment does not establish real-world causal effects.
- Multilingual support is limited to the implemented language and intent scope.
- Independent large-scale multilingual benchmarking remains future work.
- Production deployment and comprehensive independent security assessment are outside the current validated scope.

## Future Enhancements

- Expanded multilingual datasets and independent evaluation.
- Advanced causal reasoning methods.
- More comprehensive governance policy evaluation.
- Extended explainability and audit visualization.
- Broader integration with external AI systems.
- Large-scale performance and security evaluation.

## Research Contribution

SYNAPTIC-AI demonstrates a structured approach to AI action governance by combining multilingual intent processing, contextual evaluation, causal assessment, policy enforcement and auditable decision workflows in a modular architecture.

Its primary contribution is the integration of these governance stages into a testable simulation framework.

## Author

**M POOJA**

Artificial Intelligence and Data Science

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

**Repository:** https://github.com/mpooja16/SYNAPTIC-AI