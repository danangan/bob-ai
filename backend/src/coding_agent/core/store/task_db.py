import sqlite3

from ..models import TaskStatus
from .sqlite import SQLiteStore


class TaskDatabase(SQLiteStore):
    """The tables TaskStore and RunStore share. A task has runs, and a run has logs."""

    schema = """
    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        instruction TEXT NOT NULL,
        repo TEXT NOT NULL,
        base_branch TEXT NOT NULL,
        model TEXT,
        status TEXT NOT NULL, -- The latest run's, unless it's waiting for one
        result TEXT, -- Only written by versions without runs
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        schedule TEXT, -- Cron, or NULL for a one-time task
        timezone TEXT,
        next_run_at TEXT
    );
    CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        status TEXT NOT NULL,
        result TEXT,
        started_at TEXT NOT NULL,
        finished_at TEXT
    );
    CREATE INDEX IF NOT EXISTS runs_task_id ON runs (task_id, started_at);
    -- Each task can only have one unfinished run
    CREATE UNIQUE INDEX IF NOT EXISTS runs_unfinished
        ON runs (task_id) WHERE status IN ('running', 'cancelling');
    -- One row per log entry, in rowid order
    CREATE TABLE IF NOT EXISTS logs (
        id TEXT NOT NULL, -- The run's ID
        log TEXT NOT NULL CHECK (json_valid(log))
    );
    CREATE INDEX IF NOT EXISTS logs_id ON logs (id);
    """

    def _migrate(self):
        with self._transaction() as conn:
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
            for column in ("schedule", "timezone", "next_run_at"):
                if column not in columns:
                    conn.execute(f"ALTER TABLE tasks ADD COLUMN {column} TEXT")
            self._import_old_runs(conn)

    def _import_old_runs(self, conn: sqlite3.Connection):
        """Adds a run for each task that a version without runs has run. It has the
        task's ID, so it also gets the logs, including ones that an old worker that's
        still running adds later."""
        conn.execute(
            "INSERT INTO runs (id, task_id, status, result, started_at, finished_at)"
            " SELECT id, id,"
            # A pending task with logs is being retried
            " CASE status WHEN :pending THEN :failed ELSE status END,"
            " result, created_at, CASE status WHEN :running THEN NULL ELSE updated_at END"
            " FROM tasks WHERE result IS NOT NULL OR ("
            " NOT EXISTS (SELECT 1 FROM runs WHERE task_id = tasks.id)"
            " AND (status = :running OR EXISTS ("
            "SELECT 1 FROM logs WHERE logs.id = tasks.id)))"
            " ON CONFLICT (id) DO UPDATE SET status = excluded.status,"
            " result = excluded.result, finished_at = excluded.finished_at",
            {
                "pending": TaskStatus.PENDING,
                "failed": TaskStatus.FAILED,
                "running": TaskStatus.RUNNING,
            },
        )
        conn.execute("UPDATE tasks SET result = NULL WHERE result IS NOT NULL")
