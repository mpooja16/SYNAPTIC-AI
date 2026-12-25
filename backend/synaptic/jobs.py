"""Durable, local multi-process evaluation queue with fenced leases."""
import hashlib
import json
import time
from uuid import uuid4

from pydantic import BaseModel, Field

from .models import Proposal
from . import store

LEASE_SECONDS = 45
MAX_ATTEMPTS = 3


class Submission(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=100)
    proposal: Proposal


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS evaluation_jobs (
        id TEXT PRIMARY KEY, idem TEXT UNIQUE NOT NULL, fingerprint TEXT NOT NULL,
        proposal TEXT NOT NULL, status TEXT NOT NULL, created REAL NOT NULL,
        updated REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
        token TEXT, lease_until REAL, run_id TEXT REFERENCES runs(id), error TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS jobs_ready ON evaluation_jobs(status, created)")
    db.execute("""CREATE TABLE IF NOT EXISTS evaluation_workers (
        id TEXT PRIMARY KEY, last_seen REAL NOT NULL)""")


def touch_worker(id):
    with store.connection() as db:
        initialize(db)
        db.execute("""INSERT INTO evaluation_workers VALUES (?,?)
            ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen""", (id, time.time()))


def operations():
    stamp = time.time()
    with store.connection() as db:
        initialize(db)
        counts = dict(db.execute("SELECT status, COUNT(*) FROM evaluation_jobs GROUP BY status").fetchall())
        workers = db.execute("SELECT COUNT(*) FROM evaluation_workers WHERE last_seen>?",
                             (stamp - 60,)).fetchone()[0]
        runs = db.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        workers_detail = [{"id": r["id"], "last_seen": r["last_seen"],
                           "status": "recent" if r["last_seen"] > stamp - 60 else "stale"}
                          for r in db.execute("SELECT * FROM evaluation_workers ORDER BY last_seen DESC LIMIT 100")]
        agent_stats = {}
        for r in db.execute("SELECT agent, state, duration_ms, output FROM agent_executions"):
            item = agent_stats.setdefault(r["agent"], {"count": 0, "failed": 0, "timeouts": 0, "duration_sum": 0})
            item["count"] += 1
            item["failed"] += r["state"] == "failed"
            item["timeouts"] += r["state"] == "failed" and "timed out" in json.loads(r["output"]).get("error", "").lower()
            item["duration_sum"] += r["duration_ms"] or 0
        for item in agent_stats.values():
            item["mean_duration_ms"] = item.pop("duration_sum") / item["count"]
        recent_jobs = [public(r) for r in db.execute("SELECT * FROM evaluation_jobs ORDER BY updated DESC LIMIT 10")]
        durations = sorted(max(0, r["updated"] - r["created"]) for r in
                           db.execute("SELECT created, updated FROM evaluation_jobs WHERE status='completed' ORDER BY updated DESC LIMIT 200"))
        return {"jobs_by_status": counts, "recent_workers": workers, "worker_window_seconds": 60,
                "total_runs": runs, "mode": "local_sqlite", "workers": workers_detail, "agents": agent_stats,
                "queue_depth": counts.get("queued", 0), "active_jobs": counts.get("running", 0),
                "failed_jobs": counts.get("failed", 0), "recent_jobs": recent_jobs,
                "mean_job_elapsed_seconds": sum(durations) / len(durations) if durations else None}


def public(row):
    if row is None:
        return None
    return {k: row[k] for k in ("id", "status", "created", "updated", "attempts", "run_id", "error")}


def submit(request: Submission):
    proposal = request.proposal.model_dump()
    canonical = json.dumps(request.proposal.model_dump(exclude={"request_id"}), sort_keys=True, ensure_ascii=False)
    fingerprint = hashlib.sha256(canonical.encode("utf8")).hexdigest()
    stamp = time.time()
    with store.connection() as db:
        initialize(db)
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("SELECT * FROM evaluation_jobs WHERE idem=?", (request.idempotency_key,)).fetchone()
        if existing:
            if existing["fingerprint"] != fingerprint:
                raise ValueError("Idempotency key already used for a different proposal")
            return public(existing)
        id = str(uuid4())
        db.execute("""INSERT INTO evaluation_jobs
            (id, idem, fingerprint, proposal, status, created, updated) VALUES (?,?,?,?,?,?,?)""",
                   (id, request.idempotency_key, fingerprint, json.dumps(proposal), "queued", stamp, stamp))
        return public(db.execute("SELECT * FROM evaluation_jobs WHERE id=?", (id,)).fetchone())


def get(id):
    with store.connection() as db:
        initialize(db)
        return public(db.execute("SELECT * FROM evaluation_jobs WHERE id=?", (id,)).fetchone())


def recent():
    with store.connection() as db:
        initialize(db)
        return [public(r) for r in db.execute("SELECT * FROM evaluation_jobs ORDER BY created DESC LIMIT 100")]


def claim(stamp=None):
    stamp = time.time() if stamp is None else stamp
    with store.connection() as db:
        initialize(db)
        db.execute("BEGIN IMMEDIATE")
        db.execute("""UPDATE evaluation_jobs SET status='failed', token=NULL, lease_until=NULL,
            error='Lease expired after final attempt', updated=?
            WHERE status='running' AND lease_until<=? AND attempts>=?""", (stamp, stamp, MAX_ATTEMPTS))
        row = db.execute("""SELECT * FROM evaluation_jobs WHERE status='queued'
            OR (status='running' AND lease_until<=? AND attempts<?) ORDER BY created LIMIT 1""",
                         (stamp, MAX_ATTEMPTS)).fetchone()
        if not row:
            return None
        token = str(uuid4())
        db.execute("""UPDATE evaluation_jobs SET status='running', attempts=attempts+1,
            token=?, lease_until=?, updated=?, error=NULL WHERE id=?""",
                   (token, stamp + LEASE_SECONDS, stamp, row["id"]))
        return {"id": row["id"], "token": token, "proposal": json.loads(row["proposal"])}


def renew(id, token, stamp=None):
    stamp = time.time() if stamp is None else stamp
    with store.connection() as db:
        return db.execute("""UPDATE evaluation_jobs SET lease_until=?, updated=?
            WHERE id=? AND token=? AND status='running' AND lease_until>?""",
                          (stamp + LEASE_SECONDS, stamp, id, token, stamp)).rowcount == 1


def complete(job, result, stamp=None, origin="local"):
    stamp = time.time() if stamp is None else stamp
    with store.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT proposal FROM evaluation_jobs WHERE id=? AND token=?
            AND status='running' AND lease_until>?""", (job["id"], job["token"], stamp)).fetchone()
        if not row:
            return False
        run = store.save_in_transaction(db, json.loads(row["proposal"]), result)
        store.event(db, run["id"], "worker_result", {"origin": origin, "job_id": job["id"]})
        db.execute("""UPDATE evaluation_jobs SET status='completed', run_id=?, token=NULL,
            lease_until=NULL, updated=? WHERE id=?""", (run["id"], stamp, job["id"]))
        return True


def leased_proposal(id, token):
    with store.connection() as db:
        initialize(db)
        row = db.execute("""SELECT proposal FROM evaluation_jobs WHERE id=? AND token=?
            AND status='running' AND lease_until>?""", (id, token, time.time())).fetchone()
        return json.loads(row["proposal"]) if row else None


def fail(job, error, stamp=None):
    stamp = time.time() if stamp is None else stamp
    with store.connection() as db:
        return db.execute("""UPDATE evaluation_jobs SET
            status=CASE WHEN attempts>=? THEN 'failed' ELSE 'queued' END,
            error=?, token=NULL, lease_until=NULL, updated=?
            WHERE id=? AND token=? AND status='running' AND lease_until>?""",
                          (MAX_ATTEMPTS, error[:200], stamp, job["id"], job["token"], stamp)).rowcount == 1
