-- Version 3 (commit a2b6483), with the same made-up data as v0.sql, an enabled integration,
-- and a task with its own system prompt.
-- The schema is from that version's code. Don't update it to the current one.
CREATE TABLE tasks (
        id TEXT PRIMARY KEY,
        title TEXT,
        instruction TEXT NOT NULL,
        system_prompt TEXT, -- NULL for the default
        repo TEXT,
        base_branch TEXT, -- NULL without a repo
        model TEXT,
        queued INTEGER NOT NULL CHECK (queued IN (0, 1)),
        schedule TEXT, -- Cron, or NULL for a one-time task
        timezone TEXT,
        next_run_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
CREATE TABLE runs (
        id TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        status TEXT NOT NULL,
        result TEXT,
        started_at TEXT NOT NULL,
        finished_at TEXT
    );
CREATE INDEX runs_task_id ON runs (task_id, started_at);
CREATE UNIQUE INDEX runs_unfinished
        ON runs (task_id) WHERE status IN ('running', 'cancelling');
CREATE TABLE logs (
        run_id TEXT NOT NULL,
        log TEXT NOT NULL CHECK (json_valid(log))
    );
CREATE INDEX logs_run_id ON logs (run_id);
CREATE TABLE chats (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        repo TEXT,
        base_branch TEXT,
        model TEXT NOT NULL,
        history TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(history)),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
CREATE TABLE chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content TEXT NOT NULL,
        status TEXT NOT NULL,
        steps TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(steps)),
        in_history INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );
CREATE INDEX chat_messages_chat_id ON chat_messages (chat_id);
CREATE UNIQUE INDEX chat_messages_unfinished
        ON chat_messages (chat_id) WHERE status IN ('pending', 'running');
CREATE TABLE integrations (
        integration_id TEXT PRIMARY KEY,
        status TEXT NOT NULL CHECK (status IN ('enabled', 'disabled')),
        updated_at TEXT NOT NULL
    );
PRAGMA user_version = 3;

INSERT INTO tasks (id, instruction, repo, base_branch, model, queued, created_at, updated_at, schedule, timezone, next_run_at) VALUES
  ('old-success', 'Old finished job', 'verify/example', 'main', 'verify-model', 0, '2026-11-01T01:00:00.000000+00:00', '2026-11-01T01:20:00.000000+00:00', NULL, NULL, NULL),
  ('old-cancelled', 'Old unstarted job', 'verify/example', 'main', 'verify-model', 0, '2026-11-01T02:00:00.000000+00:00', '2026-11-01T02:01:00.000000+00:00', NULL, NULL, NULL),
  ('old-scheduled', 'Old monthly job', 'verify/example', 'main', 'verify-model', 0, '2026-11-01T03:00:00.000000+00:00', '2026-11-01T03:00:00.000000+00:00', '0 9 15 * *', 'UTC', '2099-01-15T09:00:00.000000+00:00'),
  ('old-running', 'Old interrupted job', 'verify/example', 'main', 'verify-model', 0, '2026-11-01T04:00:00.000000+00:00', '2026-11-01T04:01:00.000000+00:00', NULL, NULL, NULL),
  ('old-pending', 'Old queued job [calc]', 'verify/example', 'main', 'verify-model', 1, '2026-11-01T05:00:00.000000+00:00', '2026-11-01T05:00:00.000000+00:00', NULL, NULL, NULL);

INSERT INTO runs (id, task_id, status, result, started_at, finished_at) VALUES
  ('old-run-1', 'old-success', 'failed', 'First attempt broke', '2026-11-01T01:01:00.000000+00:00', '2026-11-01T01:05:00.000000+00:00'),
  ('old-run-2', 'old-success', 'success', 'Second attempt worked', '2026-11-01T01:10:00.000000+00:00', '2026-11-01T01:20:00.000000+00:00'),
  ('old-run-3', 'old-running', 'running', NULL, '2026-11-01T04:01:00.000000+00:00', NULL);

INSERT INTO logs (run_id, log) VALUES
  ('old-run-1', '{"type":"error","content":"First attempt broke","created_at":"2026-11-01T01:05:00.000000+00:00"}'),
  ('old-run-2', '{"type":"ai","content":"Saved log from the old version","created_at":"2026-11-01T01:20:00.000000+00:00"}');

INSERT INTO chats (id, title, model, created_at, updated_at) VALUES
  ('old-chat', 'Old chat', 'verify-model', '2026-11-01T06:00:00.000000+00:00', '2026-11-01T06:01:00.000000+00:00');
INSERT INTO chat_messages (chat_id, role, content, status, created_at) VALUES
  ('old-chat', 'user', 'Old question', 'success', '2026-11-01T06:00:00.000000+00:00'),
  ('old-chat', 'assistant', 'Old answer', 'success', '2026-11-01T06:01:00.000000+00:00');

INSERT INTO integrations VALUES ('jira', 'enabled', '2026-11-01T07:00:00.000000+00:00');
UPDATE tasks SET system_prompt = 'Old system prompt' WHERE id = 'old-cancelled';
