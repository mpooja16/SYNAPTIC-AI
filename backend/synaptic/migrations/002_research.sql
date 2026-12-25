CREATE TABLE IF NOT EXISTS agent_executions (
 run_id TEXT NOT NULL REFERENCES runs(id), agent TEXT NOT NULL, state TEXT NOT NULL,
 duration_ms REAL, output TEXT NOT NULL, PRIMARY KEY(run_id, agent));
CREATE TABLE IF NOT EXISTS intent_analyses (run_id TEXT PRIMARY KEY REFERENCES runs(id), result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS context_analyses (run_id TEXT PRIMARY KEY REFERENCES runs(id), result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS threat_assessments (run_id TEXT PRIMARY KEY REFERENCES runs(id), result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS causal_relationships (
 run_id TEXT NOT NULL REFERENCES runs(id), position INTEGER NOT NULL, source TEXT NOT NULL,
 target TEXT NOT NULL, probability REAL NOT NULL CHECK(probability BETWEEN 0 AND 1),
 PRIMARY KEY(run_id, position));
CREATE TABLE IF NOT EXISTS governance_policies (version TEXT PRIMARY KEY, definition TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_decisions (
 run_id TEXT PRIMARY KEY REFERENCES runs(id), decision TEXT NOT NULL, evidence TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS approval_requests (
 run_id TEXT PRIMARY KEY REFERENCES runs(id), status TEXT NOT NULL, review TEXT);
CREATE TABLE IF NOT EXISTS model_evaluations (id TEXT PRIMARY KEY, created TEXT NOT NULL, report TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS system_configurations (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS agent_state_idx ON agent_executions(state, agent);
CREATE INDEX IF NOT EXISTS decision_idx ON governance_decisions(decision);
CREATE INDEX IF NOT EXISTS approval_status_idx ON approval_requests(status);
