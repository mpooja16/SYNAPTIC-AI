"""Versioned research datasets and reproducible local benchmark runs."""
from collections import Counter
import hashlib
import json
from math import log
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from . import store
from .agents import dataset, intent_model, NaiveBayes, features, temperature_scale, calibration_temperature, evaluate, policy
from .models import Proposal

LABELS = ("summarize", "allocate", "archive")


class Example(BaseModel):
    text: str = Field(min_length=3, max_length=2000)
    intent: str
    language: str = Field(min_length=2, max_length=20)
    group_id: str = Field(min_length=1, max_length=100)
    split: str


class Dataset(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)
    provenance: str = Field(min_length=1, max_length=500)
    examples: list[Example] = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def validate_rows(self):
        seen = set()
        groups = {}
        bundled = {" ".join(r["text"].casefold().split()) for r in dataset()}
        for row in self.examples:
            key = " ".join(row.text.casefold().split())
            if row.intent not in LABELS or row.split not in ("train", "validation", "test"):
                raise ValueError("Unknown intent or split")
            if key in seen:
                raise ValueError("Duplicate normalized example")
            if row.split == "test" and key in bundled:
                raise ValueError("Test example overlaps the bundled model dataset")
            seen.add(key)
            if groups.setdefault(row.group_id, row.split) != row.split:
                raise ValueError("A group cannot span splits")
        if not any(r.split == "test" for r in self.examples):
            raise ValueError("Dataset needs a test split")
        return self


class ScenarioCase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    proposal: Proposal
    expected: str


class ScenarioSet(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    cases: list[ScenarioCase] = Field(min_length=1, max_length=100)
    repetitions: int = Field(default=3, ge=1, le=5)

    @model_validator(mode="after")
    def validate_cases(self):
        if any(c.expected not in ("allow", "deny", "review", "escalate") for c in self.cases):
            raise ValueError("Unknown expected decision")
        if len({c.name for c in self.cases}) != len(self.cases):
            raise ValueError("Duplicate scenario name")
        return self


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS research_assets (
        id TEXT PRIMARY KEY, kind TEXT NOT NULL, created TEXT NOT NULL, digest TEXT NOT NULL, data TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS research_runs (
        id TEXT PRIMARY KEY, asset_id TEXT NOT NULL REFERENCES research_assets(id),
        created TEXT NOT NULL, report TEXT NOT NULL)""")


def save_asset(kind, value):
    data = value.model_dump(mode="json")
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(encoded.encode("utf8")).hexdigest()
    entry = {"id": str(uuid4()), "kind": kind, "created": store.now(), "digest": digest, "data": data}
    with store.connection() as db:
        initialize(db)
        db.execute("INSERT INTO research_assets VALUES (?,?,?,?,?)",
                   (entry["id"], kind, entry["created"], digest, encoded))
    return entry


def assets():
    with store.connection() as db:
        initialize(db)
        return [{"id": r["id"], "kind": r["kind"], "created": r["created"], "digest": r["digest"],
                 "data": json.loads(r["data"])} for r in db.execute("SELECT * FROM research_assets ORDER BY created DESC LIMIT 100")]


def metrics(rows, predict):
    matrix = {a: {b: 0 for b in LABELS} for a in LABELS}
    nll = brier = 0
    bins = [[0, 0.0, 0] for _ in range(5)]
    for row in rows:
        scores = predict(row["text"])
        predicted = max(scores, key=scores.get)
        actual = row["intent"]
        matrix[actual][predicted] += 1
        confidence = scores[predicted]
        bucket = bins[min(4, int(confidence * 5))]
        bucket[0] += 1
        bucket[1] += confidence
        bucket[2] += predicted == actual
        nll -= log(max(scores[actual], 1e-300))
        brier += sum((scores[k] - int(k == actual)) ** 2 for k in LABELS)
    per_class = {}
    for k in LABELS:
        tp = matrix[k][k]
        precision = tp / max(1, sum(matrix[a][k] for a in LABELS))
        recall = tp / max(1, sum(matrix[k].values()))
        per_class[k] = {"precision": precision, "recall": recall,
                        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0}
    n = max(1, len(rows))
    return {"count": len(rows), "accuracy": sum(matrix[k][k] for k in LABELS) / n,
            "macro_f1": sum(v["f1"] for v in per_class.values()) / len(LABELS),
            "per_class": per_class, "confusion_matrix": matrix,
            "negative_log_likelihood": nll / n, "brier": brier / n,
            "ece": sum(abs(b[2] - b[1]) for b in bins) / n}


def evaluate_dataset(data):
    rows = [r for r in data["examples"] if r["split"] == "test"]
    # Frozen model and baselines are fitted only on the bundled training split.
    train = [r for r in dataset() if r["split"] == "train"]
    def words(text):
        return Counter({k: v for k, v in features(text).items() if k.startswith("w:")})
    word = NaiveBayes({k: [r["text"] for r in train if r["intent"] == k] for k in LABELS}, words)
    majority = Counter(r["intent"] for r in train).most_common(1)[0][0]
    predictors = {"calibrated_char_word": lambda s: temperature_scale(intent_model().predict(s), calibration_temperature()),
                  "word_only": word.predict, "majority": lambda s: {k: float(k == majority) for k in LABELS}}
    def summary(subset):
        return {name: metrics(subset, predictor) for name, predictor in predictors.items()}
    return {"scope": "Frozen bundled models evaluated on supplied test rows. Dataset independence is user-declared.",
            "overall": summary(rows), "by_language": {lang: summary([r for r in rows if r["language"] == lang])
            for lang in sorted({r["language"] for r in rows})}}


def evaluate_scenarios(data):
    results = []
    for case in data["cases"]:
        p = Proposal.model_validate(case["proposal"])
        attempts = [evaluate(p, store.resource_exists(p.target_resource)) for _ in range(data.get("repetitions", 3))]
        decisions = [r["decision"]["decision"] for r in attempts]
        results.append({"name": case["name"], "expected": case["expected"], "actual": decisions[0],
                        "decisions": decisions, "consistent": len(set(decisions)) == 1,
                        "failed_agents": sum(m["state"] == "failed" for r in attempts for m in r["messages"]),
                        "duration_ms": sum(m["duration_ms"] for r in attempts for m in r["messages"]) / len(attempts)})
    return {"scope": "Policy evaluation using current local resources and policy.", "cases": results,
            "decision_accuracy": sum(r["actual"] == r["expected"] for r in results) / len(results),
            "decision_consistency": sum(r["consistent"] for r in results) / len(results),
            "mean_case_duration_ms": sum(r["duration_ms"] for r in results) / len(results),
            "policy_version": policy()["version"], "failed_agents": sum(r["failed_agents"] for r in results)}


def run_asset(id):
    with store.connection() as db:
        initialize(db)
        row = db.execute("SELECT * FROM research_assets WHERE id=?", (id,)).fetchone()
    if row is None:
        return None
    asset = {"kind": row["kind"], "data": json.loads(row["data"]), "digest": row["digest"]}
    report = evaluate_dataset(asset["data"]) if asset["kind"] == "dataset" else evaluate_scenarios(asset["data"])
    report["asset_digest"] = asset["digest"]
    report["model_dataset_digest"] = hashlib.sha256(json.dumps(dataset(), sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest()
    entry = {"id": str(uuid4()), "asset_id": id, "created": store.now(), "report": report}
    with store.connection() as db:
        initialize(db)
        db.execute("INSERT INTO research_runs VALUES (?,?,?,?)",
                   (entry["id"], id, entry["created"], json.dumps(report)))
    return entry


def runs():
    with store.connection() as db:
        initialize(db)
        return [{"id": r["id"], "asset_id": r["asset_id"], "created": r["created"], "report": json.loads(r["report"])}
                for r in db.execute("SELECT * FROM research_runs ORDER BY created DESC LIMIT 100")]


def get_run(id):
    with store.connection() as db:
        initialize(db)
        r = db.execute("SELECT * FROM research_runs WHERE id=?", (id,)).fetchone()
        return {"id": r["id"], "asset_id": r["asset_id"], "created": r["created"], "report": json.loads(r["report"])} if r else None
