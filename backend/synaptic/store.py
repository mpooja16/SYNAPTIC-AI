import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

DB = Path(os.environ.get("SYNAPTIC_DB") or str(Path(__file__).resolve().parents[1] / "data" / "synaptic.sqlite3"))

def now():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def connection():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, created TEXT NOT NULL, proposal TEXT NOT NULL,
            result TEXT NOT NULL, status TEXT NOT NULL, review TEXT)""")
        if db.execute("PRAGMA user_version").fetchone()[0] < 1:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS resources (
                    id TEXT PRIMARY KEY, content TEXT NOT NULL, compute_units INTEGER NOT NULL DEFAULT 0,
                    archived INTEGER NOT NULL DEFAULT 0, summary TEXT);
                CREATE TABLE IF NOT EXISTS executions (
                    run_id TEXT PRIMARY KEY REFERENCES runs(id), created TEXT NOT NULL,
                    result TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL REFERENCES runs(id),
                    created TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS audit_run_idx ON audit_events(run_id, id);
                CREATE INDEX IF NOT EXISTS runs_created_idx ON runs(created);
                PRAGMA user_version=1;
            """)
        if db.execute("PRAGMA user_version").fetchone()[0] < 2:
            sql = (Path(__file__).parent / "migrations" / "002_research.sql").read_text(encoding="utf-8-sig")
            db.executescript(sql)
            with db:
                for row in db.execute("SELECT * FROM runs").fetchall():
                    project_run(db, decode(row))
                db.execute("PRAGMA user_version=2")
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
    finally:
        db.close()

def decode(row):
    if row is None:
        return None
    return {"id": row["id"], "created": row["created"], "proposal": json.loads(row["proposal"]),
            "result": json.loads(row["result"]), "status": row["status"],
            "review": json.loads(row["review"]) if row["review"] else None}

def save_in_transaction(db, proposal, result):
    id = str(uuid4())
    status = {"allow": "allowed", "deny": "denied", "review": "pending", "escalate": "escalated"}[result["decision"]["decision"]]
    db.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?, NULL)",
               (id, now(), json.dumps(proposal), json.dumps(result), status))
    event(db, id, "evaluated", result["decision"])
    run = decode(db.execute("SELECT * FROM runs WHERE id=?", (id,)).fetchone())
    project_run(db, run)
    return run

def save(proposal, result):
    with connection() as db:
        return save_in_transaction(db, proposal, result)

def get(id):
    with connection() as db:
        expire_pending(db)
        return decode(db.execute("SELECT * FROM runs WHERE id=?", (id,)).fetchone())

def list_runs():
    with connection() as db:
        expire_pending(db)
        return [decode(r) for r in db.execute("SELECT * FROM runs ORDER BY created DESC LIMIT 200")]

def review(id, payload):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        expire_pending(db, id)
        status = "approved" if payload["verdict"] == "approve" else "rejected"
        entry = {**payload, "created": now()}
        changed = db.execute("UPDATE runs SET status=?, review=? WHERE id=? AND status='pending'",
                             (status, json.dumps(entry), id)).rowcount
        if not changed:
            exists = db.execute("SELECT 1 FROM runs WHERE id=?", (id,)).fetchone()
            return None, bool(exists)
        db.execute("UPDATE approval_requests SET status=?, review=? WHERE run_id=?",
                   (status, json.dumps(entry), id))
        event(db, id, "reviewed", entry)
        return decode(db.execute("SELECT * FROM runs WHERE id=?", (id,)).fetchone()), True

def expire_pending(db, run_id=None):
    from datetime import timedelta
    from .agents import policy
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=policy()["pending_ttl_seconds"])).isoformat()
    query = "SELECT id FROM runs WHERE status='pending' AND created<=?"
    params = [cutoff]
    if run_id is not None:
        query += " AND id=?"
        params.append(run_id)
    for row in db.execute(query, params).fetchall():
        changed = db.execute("UPDATE runs SET status='expired' WHERE id=? AND status='pending'", (row["id"],)).rowcount
        if changed:
            db.execute("UPDATE approval_requests SET status='expired' WHERE run_id=?", (row["id"],))
            event(db, row["id"], "review_expired", {})

def resource_exists(resource_id):
    if not resource_id:
        return None
    with connection() as db:
        return db.execute("SELECT 1 FROM resources WHERE id=?", (resource_id,)).fetchone() is not None

def event(db, run_id, kind, detail):
    db.execute("INSERT INTO audit_events(run_id, created, kind, detail) VALUES (?, ?, ?, ?)",
               (run_id, now(), kind, json.dumps(detail)))

def events(run_id):
    with connection() as db:
        return [{"created": r["created"], "kind": r["kind"], "detail": json.loads(r["detail"])}
                for r in db.execute("SELECT * FROM audit_events WHERE run_id=? ORDER BY id", (run_id,))]

def create_resource(resource):
    with connection() as db:
        db.execute("INSERT INTO resources(id, content, compute_units) VALUES (?, ?, ?)",
                   (resource["id"], resource["content"], resource["compute_units"]))
        return dict(db.execute("SELECT * FROM resources WHERE id=?", (resource["id"],)).fetchone())

def resources():
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM resources ORDER BY id")]

def execution(run_id):
    with connection() as db:
        row = db.execute("SELECT result FROM executions WHERE run_id=?", (run_id,)).fetchone()
        return json.loads(row["result"]) if row else None

def execute(run_id, compute_units, ttl):
    from .execution import apply_action
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        expire_pending(db, run_id)
        existing = db.execute("SELECT result FROM executions WHERE run_id=?", (run_id,)).fetchone()
        if existing:
            return json.loads(existing["result"]), None
        run = decode(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())
        if not run:
            return None, "not_found"
        if run["status"] not in ("allowed", "approved"):
            return None, "not_executable"
        if run["status"] == "approved":
            from datetime import timedelta
            expiry = datetime.fromisoformat(run["review"]["created"]) + timedelta(seconds=ttl)
            if datetime.now(timezone.utc) >= expiry:
                db.execute("UPDATE runs SET status='expired' WHERE id=?", (run_id,))
                db.execute("UPDATE approval_requests SET status='expired' WHERE run_id=?", (run_id,))
                event(db, run_id, "approval_expired", {})
                return None, "expired"
        if compute_units is not None and compute_units != run["proposal"].get("compute_units", 1):
            return None, "Execution parameters differ from the evaluated proposal"
        try:
            result = apply_action(db, run["proposal"], run["proposal"].get("compute_units", 1))
        except ValueError as exc:
            event(db, run_id, "execution_failed", {"reason": str(exc)})
            return None, str(exc)
        result = {"run_id": run_id, "created": now(), "status": "verified", **result}
        db.execute("INSERT INTO executions(run_id, created, result) VALUES (?, ?, ?)",
                   (run_id, result["created"], json.dumps(result)))
        event(db, run_id, "execution_verified", result)
        return result, None

def project_run(db, run):
    """Maintain queryable projections alongside the complete original trace."""
    run_id = run["id"]
    for message in run["result"]["messages"]:
        agent, output = message["agent"], message["output"]
        db.execute("INSERT OR IGNORE INTO agent_executions VALUES (?, ?, ?, ?, ?)",
                   (run_id, agent, message.get("state", "completed"), message.get("duration_ms"), json.dumps(output)))
        table = {"intent":"intent_analyses", "context":"context_analyses", "causal":"threat_assessments"}.get(agent)
        if table:
            db.execute(f"INSERT OR IGNORE INTO {table} VALUES (?, ?)", (run_id, json.dumps(output)))
    for i, edge in enumerate(run["proposal"].get("edges", [])):
        db.execute("INSERT OR IGNORE INTO causal_relationships VALUES (?, ?, ?, ?, ?)",
                   (run_id, i, edge["source"], edge["target"], edge["probability"]))
    decision = run["result"]["decision"]
    db.execute("INSERT OR IGNORE INTO governance_decisions VALUES (?, ?, ?)",
               (run_id, decision["decision"], json.dumps(decision)))
    if run["status"] in ("pending", "approved", "rejected", "expired"):
        db.execute("INSERT OR IGNORE INTO approval_requests VALUES (?, ?, ?)",
                   (run_id, run["status"], json.dumps(run["review"]) if run["review"] else None))

def record_report(report):
    import hashlib
    payload = json.dumps(report, sort_keys=True)
    key = hashlib.sha256(payload.encode()).hexdigest()
    with connection() as db:
        db.execute("INSERT OR IGNORE INTO model_evaluations VALUES (?, ?, ?)", (key, now(), payload))

def record_configuration(policy):
    with connection() as db:
        db.execute("INSERT OR IGNORE INTO governance_policies VALUES (?, ?)",
                   (policy["version"], json.dumps(policy)))
        db.execute("INSERT OR REPLACE INTO system_configurations VALUES (?, ?)",
                   ("active_policy", json.dumps(policy)))
