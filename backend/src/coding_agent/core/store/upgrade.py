"""Upgrades the tables in task_db.py. Each version's SQL is kept as it was then, so it
doesn't use the current schema."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from .sqlite import BUSY_TIMEOUT_SECONDS
from .task_db import VERSION


def needs_upgrade(path: Path) -> bool:
    if not path.exists():
        return False
    with closing(_connect(path)) as conn:
        return _is_outdated(conn)


def upgrade(path: Path):
    """Backs up the database, then upgrades it or changes nothing. No worker may be
    running, since it and its run need the old tables."""
    with closing(_connect(path)) as conn:
        # Locks the DB first, so the backup has everything
        conn.execute("BEGIN IMMEDIATE")
        try:
            # Another process may have just upgraded it
            if _is_outdated(conn):
                _back_up(path)
                if _version(conn) < 1:
                    _add_runs(conn)
                    _remove_task_status(conn)
                _add_title(conn)
                conn.execute(f"PRAGMA user_version = {VERSION}")
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise


def _connect(path: Path) -> sqlite3.Connection:
    # Otherwise, Python could commit before the end
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def _version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def _is_outdated(conn: sqlite3.Connection) -> bool:
    return _version(conn) < VERSION and bool(_columns(conn, "tasks"))


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def _back_up(path: Path):
    # mkstemp makes it private, since the settings include encrypted secrets
    fd, temp_path = tempfile.mkstemp(dir=path.parent)
    os.close(fd)
    try:
        with (
            closing(_connect(path)) as source,
            closing(sqlite3.connect(temp_path)) as backup,
        ):
            source.backup(backup)
        os.replace(temp_path, path.with_name(f"{path.name}.before-v{VERSION}"))
    except BaseException:
        os.unlink(temp_path)
        raise


def _add_runs(conn: sqlite3.Connection):
    """Version 0 includes databases from before runs, schedules and logs."""
    columns = _columns(conn, "tasks")
    for column in ("schedule", "timezone", "next_run_at"):
        if column not in columns:
            conn.execute(f"ALTER TABLE tasks ADD COLUMN {column} TEXT")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, task_id TEXT NOT NULL,"
        " status TEXT NOT NULL, result TEXT, started_at TEXT NOT NULL,"
        " finished_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS logs"
        " (id TEXT NOT NULL, log TEXT NOT NULL CHECK (json_valid(log)))"
    )
    # Their logs have the task's ID, so their run needs it too
    conn.execute(
        "INSERT INTO runs (id, task_id, status, result, started_at, finished_at)"
        " SELECT id, id,"
        # A pending task with logs is being retried
        " CASE status WHEN 'pending' THEN 'failed' ELSE status END,"
        " result, created_at, CASE status WHEN 'running' THEN NULL ELSE updated_at END"
        " FROM tasks WHERE result IS NOT NULL OR ("
        " NOT EXISTS (SELECT 1 FROM runs WHERE task_id = tasks.id)"
        " AND (status IN ('running', 'success', 'failed')"
        " OR EXISTS (SELECT 1 FROM logs WHERE logs.id = tasks.id)))"
        # A worker from before runs saved its result after the run was added
        " ON CONFLICT (id) DO UPDATE SET status = excluded.status,"
        " result = excluded.result, finished_at = excluded.finished_at"
    )


def _remove_task_status(conn: sqlite3.Connection):
    conn.execute(
        "ALTER TABLE tasks ADD COLUMN queued INTEGER NOT NULL DEFAULT 0"
        " CHECK (queued IN (0, 1))"
    )
    conn.execute("UPDATE tasks SET queued = status = 'pending'")
    changed = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE status <> CASE WHEN queued THEN 'pending'"
        " ELSE COALESCE((SELECT runs.status FROM runs WHERE runs.task_id = tasks.id"
        " ORDER BY runs.started_at DESC, runs.rowid DESC LIMIT 1),"
        " CASE WHEN schedule IS NULL THEN 'cancelled' ELSE 'scheduled' END) END"
    ).fetchone()[0]
    if changed:
        raise RuntimeError(
            f"Can't upgrade the database: {changed} task(s) don't have the status of"
            " their latest run"
        )
    conn.execute("ALTER TABLE tasks DROP COLUMN status")
    conn.execute("ALTER TABLE tasks DROP COLUMN result")
    conn.execute("DROP INDEX IF EXISTS logs_id")
    conn.execute("ALTER TABLE logs RENAME COLUMN id TO run_id")


def _add_title(conn: sqlite3.Connection):
    conn.execute("ALTER TABLE tasks ADD COLUMN title TEXT")
