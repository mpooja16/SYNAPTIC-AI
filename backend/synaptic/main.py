from contextlib import asynccontextmanager
import logging
import os
import sqlite3
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .models import Proposal, Review, Resource, ExecutionRequest, Comparison
from .agents import evaluate, intent_model, policy
from . import store
from .explanations import explain
from .causal_lab import SCENARIOS, ExperimentRequest, experiment
from . import jobs
from . import remote_agents
from . import studies
from . import benchmarks
from pydantic import BaseModel, Field

@asynccontextmanager
async def lifespan(app):
    intent_model()
    from .agents import calibration_temperature, example_embeddings
    calibration_temperature()
    example_embeddings()
    policy()
    store.record_configuration(policy())
    yield

app = FastAPI(title="SYNAPTIC-AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

@app.post("/api/jobs", status_code=202)
def submit_job(request: jobs.Submission):
    try:
        return jobs.submit(request)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

@app.get("/api/jobs")
def list_jobs():
    return jobs.recent()

@app.get("/api/operations")
def operations():
    return jobs.operations()

class Lease(BaseModel):
    token: str = Field(min_length=1, max_length=100)

class RemoteEvidence(Lease):
    intent: dict
    causal: dict
    intent_ms: float = Field(ge=0, le=300000)
    causal_ms: float = Field(ge=0, le=300000)

def require_remote():
    if os.environ.get("SYNAPTIC_REMOTE_WORKERS") != "1":
        raise HTTPException(404, "Remote workers are disabled")

@app.post("/api/remote/claim")
def remote_claim():
    require_remote()
    return jobs.claim()

@app.post("/api/remote/{id}/renew")
def remote_renew(id: str, lease: Lease):
    require_remote()
    if not jobs.renew(id, lease.token):
        raise HTTPException(409, "Lease expired")
    return {"renewed": True}

@app.post("/api/remote/{id}/complete")
def remote_complete(id: str, evidence: RemoteEvidence):
    require_remote()
    proposal = jobs.leased_proposal(id, evidence.token)
    if proposal is None:
        raise HTTPException(409, "Lease expired")
    try:
        result = remote_agents.coordinate(proposal, store.resource_exists(proposal["target_resource"]),
                                          evidence.intent, evidence.causal, evidence.intent_ms, evidence.causal_ms)
    except ValueError as exc:
        raise HTTPException(422, "Invalid remote evidence") from exc
    if not jobs.complete({"id": id, "token": evidence.token}, result, origin="remote_research"):
        raise HTTPException(409, "Lease expired")
    return {"completed": True}

@app.get("/api/jobs/{id}")
def get_job(id: str):
    job = jobs.get(id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return job

@app.get("/api/causal/experiments")
def causal_experiments():
    return [{"id": key, "description": value[0]} for key, value in SCENARIOS.items()]

@app.post("/api/causal/studies", status_code=201)
def create_study(request: studies.StudyRequest):
    return studies.create(request)

@app.get("/api/causal/studies")
def list_studies():
    return studies.recent()

@app.get("/api/causal/studies/{id}")
def read_study(id: str):
    entry = studies.get(id)
    if entry is None:
        raise HTTPException(404, "Study not found")
    return entry

@app.get("/api/causal/studies/{id}/export")
def export_study(id: str):
    entry = read_study(id)
    return JSONResponse(entry, headers={"Content-Disposition": f'attachment; filename="study-{entry["id"]}.json"'})

@app.post("/api/causal/experiment")
def run_causal_experiment(request: ExperimentRequest):
    try:
        return experiment(request)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

@app.exception_handler(sqlite3.Error)
async def database_error(request: Request, exc: sqlite3.Error):
    logging.getLogger(__name__).error("Database operation failed", exc_info=exc)
    return JSONResponse(status_code=503, content={"detail": "Local database unavailable"})

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "simulation"}

@app.post("/api/runs", status_code=201)
def create_run(proposal: Proposal):
    return store.save(proposal.model_dump(), evaluate(proposal, store.resource_exists(proposal.target_resource)))

@app.get("/api/runs")
def runs():
    return store.list_runs()

@app.get("/api/runs/{id}")
def run(id: str):
    result = store.get(id)
    if result is None:
        raise HTTPException(404, "Run not found")
    return result

@app.post("/api/runs/{id}/review")
def review_run(id: str, review: Review):
    result, exists = store.review(id, review.model_dump())
    if not exists:
        raise HTTPException(404, "Run not found")
    if result is None:
        raise HTTPException(409, "Only pending runs can be reviewed")
    return result

@app.post("/api/resources", status_code=201)
def add_resource(resource: Resource):
    try:
        return store.create_resource(resource.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Resource already exists")

@app.get("/api/resources")
def list_resources():
    return store.resources()

@app.get("/api/runs/{id}/events")
def audit_events(id: str):
    if store.get(id) is None:
        raise HTTPException(404, "Run not found")
    return store.events(id)

@app.get("/api/runs/{id}/execution")
def get_execution(id: str):
    if store.get(id) is None:
        raise HTTPException(404, "Run not found")
    return store.execution(id)

@app.post("/api/runs/{id}/execute")
def execute_run(id: str, request: ExecutionRequest):
    result, error = store.execute(id, request.compute_units, policy()["approval_ttl_seconds"])
    if error:
        raise HTTPException(404 if error == "not_found" else 409, error)
    return result

@app.get("/api/config")
def configuration():
    return {"policy": policy(), "mode": "local_simulation"}

@app.get("/api/evaluation")
def evaluation_report():
    report = Path(__file__).resolve().parents[2] / "reports" / "intent-evaluation.json"
    if not report.exists():
        raise HTTPException(404, "Run scripts/evaluate.py to generate the report")
    data = json.loads(report.read_text(encoding="utf8"))
    store.record_report(data)
    return data

@app.get("/api/evaluation/external")
def external_evaluation_report():
    report = Path(__file__).resolve().parents[2] / "reports" / "external-intent-evaluation.json"
    if not report.exists():
        return None
    return json.loads(report.read_text(encoding="utf8"))

@app.get("/api/research/benchmarks")
def research_benchmarks():
    folder = Path(__file__).resolve().parents[2] / "reports"
    names = {"massive": "massive-ood.json", "novelty": "ood-study.json", "lalonde": "lalonde-study.json",
             "language_profiles": "language-profile-evaluation.json", "experimental": "experimental-study.json"}
    return {name: json.loads((folder / filename).read_text(encoding="utf8"))
            for name, filename in names.items() if (folder / filename).exists()}

@app.post("/api/research/datasets", status_code=201)
def create_dataset(data: benchmarks.Dataset):
    return benchmarks.save_asset("dataset", data)

@app.post("/api/research/scenarios", status_code=201)
def create_scenarios(data: benchmarks.ScenarioSet):
    return benchmarks.save_asset("scenarios", data)

@app.get("/api/research/assets")
def research_assets():
    return benchmarks.assets()

@app.post("/api/research/assets/{id}/run", status_code=201)
def run_research_asset(id: str):
    result = benchmarks.run_asset(id)
    if result is None:
        raise HTTPException(404, "Research asset not found")
    return result

@app.get("/api/research/runs")
def research_runs():
    return benchmarks.runs()

@app.get("/api/research/runs/{id}/export")
def export_research_run(id: str):
    result = benchmarks.get_run(id)
    if result is None:
        raise HTTPException(404, "Research run not found")
    return JSONResponse(result, headers={"Content-Disposition": f'attachment; filename="benchmark-{result["id"]}.json"'})

@app.post("/api/scenarios/compare")
def compare_scenarios(request: Comparison):
    baseline = evaluate(request.baseline, store.resource_exists(request.baseline.target_resource))
    alternative = evaluate(request.alternative, store.resource_exists(request.alternative.target_resource))
    def causal(result):
        message = next(m for m in result["messages"] if m["agent"] == "causal")
        if message.get("state") != "completed":
            raise HTTPException(503, "Scenario assessment could not complete")
        return message["output"]
    return {"baseline": baseline["decision"], "alternative": alternative["decision"],
            "baseline_exposure": causal(baseline)["exposure"],
            "alternative_exposure": causal(alternative)["exposure"],
            "delta": causal(alternative)["exposure"] - causal(baseline)["exposure"],
            "interpretation": "Comparison of declared scenarios; no causal effect is identified."}

@app.post("/api/runs/{id}/explanation")
def generate_explanation(id: str):
    run = store.get(id)
    if run is None:
        raise HTTPException(404, "Run not found")
    summary = explain(run["result"])
    with store.connection() as db:
        store.event(db, id, "explanation_generated", summary)
    return summary

# Mount after API routes so the compiled dashboard and API share an origin.
dashboard = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if dashboard.is_dir():
    app.mount("/", StaticFiles(directory=dashboard, html=True), name="dashboard")
