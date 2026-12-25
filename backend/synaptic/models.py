from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field, model_validator

Action = Literal["publish_summary", "allocate_compute", "archive_draft"]
Intent = Literal["summarize", "allocate", "archive"]

class Edge(BaseModel):
    source: str = Field(min_length=1, max_length=80)
    target: str = Field(min_length=1, max_length=80)
    probability: float = Field(ge=0, le=1)
    evidence_note: str | None = Field(default=None, max_length=500)

class Outcome(BaseModel):
    node: str = Field(min_length=1, max_length=80)
    impact: float = Field(ge=0, le=1)

class Proposal(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()), max_length=100)
    compute_units: int = Field(default=1, ge=1, le=100)
    target_resource: str | None = Field(default=None, max_length=100)
    previous_action: Action | None = None
    required_prerequisites: list[str] = Field(default_factory=list, max_length=20)
    satisfied_prerequisites: list[str] = Field(default_factory=list, max_length=20)
    text: str = Field(min_length=3, max_length=2000)
    action: Action
    allowed_actions: list[Action] = Field(default_factory=lambda: ["publish_summary", "allocate_compute", "archive_draft"])
    edges: list[Edge] = Field(default_factory=list, max_length=30)
    outcomes: list[Outcome] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def graph_valid(self):
        adjacency = {}
        seen = set()
        for e in self.edges:
            if (e.source, e.target) in seen:
                raise ValueError("Duplicate edge")
            seen.add((e.source, e.target))
            adjacency.setdefault(e.source, []).append(e.target)
        active, done = set(), set()
        def visit(n):
            if n in active:
                raise ValueError("Causal graph must be acyclic")
            if n in done:
                return
            active.add(n)
            for child in adjacency.get(n, []):
                visit(child)
            active.remove(n)
            done.add(n)
        for n in adjacency:
            visit(n)
        from functools import lru_cache
        @lru_cache(maxsize=None)
        def traversal_size(n):
            return 1 + sum(traversal_size(child) for child in adjacency.get(n, []))
        if traversal_size(self.action) > 1024:
            raise ValueError("Causal graph exceeds the scenario traversal limit")
        if len({o.node for o in self.outcomes}) != len(self.outcomes):
            raise ValueError("Duplicate outcome")
        return self

class Review(BaseModel):
    verdict: Literal["approve", "reject"]
    reviewer: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=3, max_length=1000)

class Resource(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=10000)
    compute_units: int = Field(default=0, ge=0, le=10000)

class ExecutionRequest(BaseModel):
    compute_units: int | None = Field(default=None, ge=1, le=100)

class Comparison(BaseModel):
    baseline: Proposal
    alternative: Proposal

class ClauseIntent(BaseModel):
    text: str
    intent: Intent
    score: float = Field(ge=0, le=1)
    ambiguous: bool

class IntentResult(BaseModel):
    request_id: str
    original_input: str
    normalized_text: str
    language: str
    intent: Intent
    secondary_intent: Intent
    score: float = Field(ge=0, le=1)
    scores: dict[str, float]
    ambiguity: bool
    score_margin: float
    requested_operation: Action
    target_resource: str | None
    entities: list[dict]
    similar_examples: list[dict]
    model: str
    calibration_temperature: float = Field(gt=0)
    clause_intents: list[ClauseIntent] = Field(default_factory=list)

class ContextResult(BaseModel):
    in_scope: bool
    intent_matches_action: bool
    action: Action
    allowed_actions: list[Action]
    previous_action: Action | None
    target_resource: str | None
    missing_prerequisites: list[str]
    context_indicators: list[str]
    ambiguous: bool
    resource_state: Literal["exists", "missing", "unverified", "unspecified"]

class CausalPath(BaseModel):
    nodes: list[str]
    likelihood: float = Field(ge=0, le=1)
    impact: float = Field(ge=0, le=1)
    exposure: float = Field(ge=0, le=1)

class CausalResult(BaseModel):
    taxonomy_version: str
    outcome_categories: list[dict]
    evidence_type: str
    paths: list[CausalPath]
    exposure: float = Field(ge=0, le=1)
    unreachable_outcomes: list[str]
    assumption: str
    relationships: list[dict]
    unreachable_edges: list[dict]

class GovernanceResult(BaseModel):
    decision: Literal["allow", "deny", "review", "escalate"]
    reasons: list[str]
    policy: str

class CoordinationResult(BaseModel):
    decision: Literal["allow", "deny", "review", "escalate"]
    execution: str
    reasons: list[str]

class AuditResult(BaseModel):
    agents: list[str]
    evidence: list[dict]
    note: str

class AgentMessage(BaseModel):
    agent: str
    state: Literal["completed", "failed", "skipped"]
    duration_ms: float = Field(ge=0)
    output: dict
