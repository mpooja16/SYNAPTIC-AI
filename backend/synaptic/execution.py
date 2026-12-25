"""Registered local SQLite transformations for the simulated workspace."""
import re

def apply_action(db, proposal, compute_units):
    resource_id = proposal.get("target_resource")
    row = db.execute("SELECT * FROM resources WHERE id=?", (resource_id,)).fetchone()
    if not row:
        raise ValueError("Target resource does not exist")
    action = proposal["action"]
    if action == "publish_summary":
        sentences = re.split(r"(?<=[.!?।])\s+", row["content"].strip())
        summary = " ".join(sentences[:2])
        db.execute("UPDATE resources SET summary=? WHERE id=?", (summary, resource_id))
        actual = db.execute("SELECT summary FROM resources WHERE id=?", (resource_id,)).fetchone()[0]
        expected = summary
    elif action == "allocate_compute":
        expected = row["compute_units"] + compute_units
        if expected > 10000:
            raise ValueError("Resource capacity exceeded")
        db.execute("UPDATE resources SET compute_units=? WHERE id=?", (expected, resource_id))
        actual = db.execute("SELECT compute_units FROM resources WHERE id=?", (resource_id,)).fetchone()[0]
    elif action == "archive_draft":
        if row["archived"]:
            raise ValueError("Resource is already archived")
        expected = 1
        db.execute("UPDATE resources SET archived=1 WHERE id=?", (resource_id,))
        actual = db.execute("SELECT archived FROM resources WHERE id=?", (resource_id,)).fetchone()[0]
    else:
        raise ValueError("Action is not registered")
    if actual != expected:
        raise RuntimeError("Local verification failed")
    return {"action": action, "resource": resource_id, "verified_value": actual}
