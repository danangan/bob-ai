import json
import sqlite3
import uuid
from dataclasses import dataclass

from ..models import TaskStatus
from ..redaction import redact_log
from ..schedule import next_run
from .sqlite import now, to_text
from .task_db import TaskDatabase

UNFINISHED = (TaskStatus.RUNNING, TaskStatus.CANCELLING)


@dataclass(frozen=True)
class Run:
    id: str
    task_id: str
    instruction: str
    repo: str
    base_branch: str
    model: str | None


def _next_run_at(task: sqlite3.Row) -> str | None:
    if task["schedule"] is None:
        return None
    return to_text(next_run(task["schedule"], task["timezone"]))


class RunStore(TaskDatabase):
    """Starts and ends runs, which also sets their task's status, and stores logs."""

    def start_next_run(self) -> Run | None:
        """Starts a run of the task that's been due the longest, or of the oldest
        pending one if no scheduled task is due or pending."""
        # Locks the DB first, so the task can't be deleted or started twice in between
        with self._transaction() as conn:
            task = conn.execute(
                "SELECT * FROM tasks WHERE status = ?"
                " OR (next_run_at <= ? AND status NOT IN (?, ?))"
                " ORDER BY schedule IS NULL, next_run_at, created_at LIMIT 1",
                (TaskStatus.PENDING, now(), *UNFINISHED),
            ).fetchone()
            if task is None:
                return None
            run_id = str(uuid.uuid4())
            conn.execute(
                "INSERT INTO runs (id, task_id, status, started_at)"
                " VALUES (?, ?, ?, ?)",
                (run_id, task["id"], TaskStatus.RUNNING, now()),
            )
            self._update_task(conn, task["id"], TaskStatus.RUNNING)
        return Run(
            id=run_id,
            task_id=task["id"],
            instruction=task["instruction"],
            repo=task["repo"],
            base_branch=task["base_branch"],
            model=task["model"],
        )

    def _update_task(self, conn: sqlite3.Connection, task_id: str, status: str):
        """Called when a run starts and ends. Both set the next run to a future time, so
        missed ones run once, and ones due during a run of the same task are skipped."""
        task = conn.execute(
            "SELECT schedule, timezone FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        conn.execute(
            "UPDATE tasks SET status = ?, next_run_at = ?, updated_at = ? WHERE id = ?",
            (status, _next_run_at(task), now(), task_id),
        )

    def get_run(self, run_id: str) -> Run | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT runs.id, task_id, instruction, repo, base_branch, model"
                " FROM runs JOIN tasks ON tasks.id = task_id WHERE runs.id = ?",
                (run_id,),
            ).fetchone()
        return Run(**dict(row)) if row else None

    def list_runs(self, task_id: str, limit: int, offset: int = 0) -> dict:
        """Returns a page of runs, newest first, and the total number of runs."""
        return self._get_page(
            "id, status, result, started_at, finished_at",
            "runs WHERE task_id = ?",
            "started_at DESC, rowid DESC",
            limit,
            offset,
            (task_id,),
        )

    def finish_run(self, run_id: str, status: TaskStatus, result: str):
        """Does nothing if the run has already ended."""
        with self._transaction() as conn:
            self._end(conn, run_id, status, result)

    def _end(
        self,
        conn: sqlite3.Connection,
        run_id: str,
        status: TaskStatus,
        result: str | None,
    ):
        run = conn.execute(
            "UPDATE runs SET status = ?, result = ?, finished_at = ?"
            " WHERE id = ? AND status IN (?, ?) RETURNING task_id",
            (status, result, now(), run_id, *UNFINISHED),
        ).fetchone()
        if run is None:
            return
        if status == TaskStatus.FAILED:
            self._add_log(conn, run_id, {"type": "error", "content": result})
        elif status == TaskStatus.CANCELLED:
            log = {"type": "cancelled", "content": "Cancelled by the user"}
            self._add_log(conn, run_id, log)
        self._update_task(conn, run["task_id"], status)

    def end_interrupted_runs(self, reason: str) -> list[str]:
        """Marks running runs as failed and cancelling ones as cancelled. Returns
        their IDs. Only for the worker, which does one run at a time."""
        with self._transaction() as conn:
            # An old worker may have finished a task since this store was opened
            self._import_old_runs(conn)
            runs = conn.execute(
                "SELECT id, status FROM runs WHERE status IN (?, ?)", UNFINISHED
            ).fetchall()
            for run in runs:
                if run["status"] == TaskStatus.CANCELLING:
                    self._end(conn, run["id"], TaskStatus.CANCELLED, None)
                else:
                    self._end(conn, run["id"], TaskStatus.FAILED, reason)
        return [run["id"] for run in runs]

    def is_cancelling(self, run_id: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM runs WHERE id = ? AND status = ?",
                (run_id, TaskStatus.CANCELLING),
            ).fetchone()
        return row is not None

    def add_log(self, run_id: str, log: dict):
        with self._connect() as conn:
            self._add_log(conn, run_id, log)

    def _add_log(self, conn: sqlite3.Connection, run_id: str, log: dict):
        conn.execute(
            "INSERT INTO logs (id, log) VALUES (?, ?)",
            (run_id, json.dumps(redact_log(log) | {"created_at": now()})),
        )

    def get_logs(self, run_id: str, after: int = 0) -> list[dict]:
        """Returns the logs whose `seq` is greater than `after`, oldest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT rowid AS seq, log FROM logs WHERE id = ? AND rowid > ?"
                " ORDER BY rowid",
                (run_id, after),
            ).fetchall()
        return [json.loads(row["log"]) | {"seq": row["seq"]} for row in rows]
