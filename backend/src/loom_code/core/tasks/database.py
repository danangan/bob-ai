from ..database.sqlite import SQLiteStore
from .models import TaskStatus

# Increase it when the tables change, and add the change to upgrade.py
VERSION = 8

# A task's status isn't stored, so it can't differ from its latest run's
STATUS = f"""CASE
    WHEN queued THEN '{TaskStatus.PENDING}'
    ELSE COALESCE(
        (
            SELECT runs.status FROM runs WHERE runs.task_id = tasks.id
            ORDER BY runs.started_at DESC, runs.rowid DESC LIMIT 1
        ),
        CASE
            WHEN schedule IS NULL THEN '{TaskStatus.CANCELLED}'
            ELSE '{TaskStatus.SCHEDULED}'
        END
    )
END"""


class OutdatedDatabaseError(Exception):
    pass


class TaskDatabase(SQLiteStore):
    """The tables TaskStore and RunStore share. A task has runs, and a run has logs."""

    schema = """
    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        title TEXT,
        instruction TEXT NOT NULL,
        system_prompt TEXT, -- NULL for the default
        repo TEXT,
        repos TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(repos)),
        base_branch TEXT, -- NULL without a repo
        model TEXT,
        timeout_minutes INTEGER NOT NULL DEFAULT 15 CHECK (timeout_minutes > 0),
        queued INTEGER NOT NULL CHECK (queued IN (0, 1)),
        schedule TEXT, -- Cron, or NULL for a one-time task
        timezone TEXT,
        next_run_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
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
        run_id TEXT NOT NULL,
        log TEXT NOT NULL CHECK (json_valid(log))
    );
    CREATE INDEX IF NOT EXISTS logs_run_id ON logs (run_id);
    """

    def _prepare(self):
        with self._transaction() as conn:
            tables = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'tasks'"
            ).fetchone()
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if tables is None and version == 0:
                conn.execute(f"PRAGMA user_version = {VERSION}")
            elif version != VERSION:
                raise OutdatedDatabaseError(
                    f"{self._path} has version {version}, but this needs {VERSION}."
                    " Restart the app, and make sure it's up to date."
                )
