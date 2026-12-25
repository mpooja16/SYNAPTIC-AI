"""Persist reproducible experiments over explicitly supplied causal models."""
import json
import random
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from . import store
from .causal_lab import BinarySCM, Node


class StudyRequest(BaseModel):
    hypothesis: str = Field(min_length=3, max_length=1000)
    nodes: list[Node] = Field(min_length=2, max_length=10)
    treatment: str = Field(min_length=1, max_length=80)
    outcome: str = Field(min_length=1, max_length=80)
    baseline: int = Field(default=0, ge=0, le=1)
    intervention: int = Field(default=1, ge=0, le=1)
    samples: int = Field(default=5000, ge=100, le=50000)
    seed: int = Field(default=42, ge=0, le=2147483647)

    @model_validator(mode="after")
    def validate_model(self):
        if any(not n.name.strip() or len(n.name) > 80 or len(n.parents) > 5 for n in self.nodes):
            raise ValueError("Node names and parent counts must be bounded")
        model = BinarySCM(self.nodes)
        if self.treatment not in model.names or self.outcome not in model.names or self.treatment == self.outcome:
            raise ValueError("Treatment and outcome must be distinct model nodes")
        if self.baseline == self.intervention:
            raise ValueError("Baseline and intervention must differ")
        return self


def calculate(request: StudyRequest):
    model = BinarySCM(request.nodes)
    def risk(value):
        return sum(weight * state[request.outcome] for state, weight in
                   model.distribution({request.treatment: value}))
    exact = [risk(v) for v in (request.baseline, request.intervention)]
    rng = random.Random(request.seed)
    estimates = [sum(model.sample(rng, {request.treatment: v})[request.outcome]
                     for _ in range(request.samples)) / request.samples
                 for v in (request.baseline, request.intervention)]
    return {"exact_risks": exact, "simulated_risks": estimates, "exact_difference": exact[1] - exact[0],
            "simulated_difference": estimates[1] - estimates[0],
            "evidence_type": "user_specified_hypothesis",
            "assumption": "Independent binary mechanisms with supplied conditional probabilities. "
                          "Intervention results hold within this model."}


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS causal_studies (
        id TEXT PRIMARY KEY, created TEXT NOT NULL, request TEXT NOT NULL, result TEXT NOT NULL)""")


def create(request: StudyRequest):
    result = calculate(request)
    entry = {"id": str(uuid4()), "created": store.now(), "request": request.model_dump(mode="json"), "result": result}
    with store.connection() as db:
        initialize(db)
        db.execute("INSERT INTO causal_studies VALUES (?,?,?,?)",
                   (entry["id"], entry["created"], json.dumps(entry["request"]), json.dumps(result)))
    return entry


def read_row(row):
    return {"id": row["id"], "created": row["created"], "request": json.loads(row["request"]),
            "result": json.loads(row["result"])}


def recent():
    with store.connection() as db:
        initialize(db)
        return [read_row(r) for r in db.execute("SELECT * FROM causal_studies ORDER BY created DESC LIMIT 100")]


def get(id):
    with store.connection() as db:
        initialize(db)
        row = db.execute("SELECT * FROM causal_studies WHERE id=?", (id,)).fetchone()
        return read_row(row) if row else None
