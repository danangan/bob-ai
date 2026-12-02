import json
import re
import sqlite3
import uuid
from dataclasses import dataclass

from ..database.sqlite import now, to_text
from ..security.redaction import redact_log
from .database import STATUS, TaskDatabase
from .models import RunStatus
from .schedule import next_run

UNFINISHED = (RunStatus.RUNNING, RunStatus.CANCELLING)


@dataclass(frozen=True)
class RunInput:
    """What the agent needs to do a run."""

    id: str
    task_id: str
    instruction: str
    repo: str | None
    repos: list[str]
    model: str | None
    system_prompt: str | None
    timeout_minutes: int


def _next_run_at(task: sqlite3.Row) -> str | None:
    if task["schedule"] is None:
        return None
    return to_text(next_run(task["schedule"], task["timezone"]))


class RunStore(TaskDatabase):
    """Starts and ends runs, and stores their logs."""

    def start_next_run(self) -> RunInput | None:
        """Starts a run of the task that's been due the longest, or of the oldest
        pending one if no scheduled task is due or pending."""
        # Locks the DB first, so the task can't be deleted or started twice in between
        with self._transaction() as conn:
            task = conn.execute(
                "SELECT * FROM tasks WHERE queued"
                f" OR (next_run_at <= ? AND {STATUS} NOT IN (?, ?))"
                " ORDER BY schedule IS NULL, next_run_at, created_at LIMIT 1",
                (now(), *UNFINISHED),
            ).fetchone()
            if task is None:
                return None
            run_id = str(uuid.uuid4())
            conn.execute(
                "INSERT INTO runs (id, task_id, status, started_at)"
                " VALUES (?, ?, ?, ?)",
                (run_id, task["id"], RunStatus.RUNNING, now()),
            )
            conn.execute("UPDATE tasks SET queued = 0 WHERE id = ?", (task["id"],))
            self._set_next_run(conn, task["id"])
        return RunInput(
            id=run_id,
            task_id=task["id"],
            instruction=task["instruction"],
            repo=task["repo"],
            repos=json.loads(task["repos"]),
            model=task["model"],
            system_prompt=task["system_prompt"],
            timeout_minutes=task["timeout_minutes"],
        )

    def get_task_model(self, task_id: str) -> str:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT model FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        return row["model"]

    def _set_next_run(self, conn: sqlite3.Connection, task_id: str):
        """Called when a run starts and ends. Both set it to a future time, so missed
        ones run once, and ones due during a run of the same task are skipped."""
        task = conn.execute(
            "SELECT schedule, timezone FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        conn.execute(
            "UPDATE tasks SET next_run_at = ?, updated_at = ? WHERE id = ?",
            (_next_run_at(task), now(), task_id),
        )

    def get_run_input(self, run_id: str) -> RunInput | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT runs.id, task_id, instruction, repo, repos, model,"
                " system_prompt, timeout_minutes"
                " FROM runs JOIN tasks ON tasks.id = task_id WHERE runs.id = ?",
                (run_id,),
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["repos"] = json.loads(data["repos"])
        return RunInput(**data)

    def list_runs(
        self,
        task_id: str,
        limit: int,
        offset: int = 0,
        status: RunStatus | None = None,
        order: str = "desc",
    ) -> dict:
        """Returns a page of runs and the total. Filter by status; sort by start date."""
        direction = "ASC" if order == "asc" else "DESC"
        page = self._get_page(
            "id, status, result, started_at, finished_at",
            "runs WHERE task_id = ? AND (? IS NULL OR status = ?)",
            f"started_at {direction}, rowid {direction}",
            limit,
            offset,
            (task_id, status, status),
        )
        for run in page["items"]:
            run["pr_url"] = _find_pr_url(run["result"])
            run["results"] = _find_results(run["result"])
        return page

    def finish_run(self, run_id: str, status: RunStatus, result: str):
        """Does nothing if the run has already ended."""
        with self._transaction() as conn:
            self._end(conn, run_id, status, result)

    def _end(
        self,
        conn: sqlite3.Connection,
        run_id: str,
        status: RunStatus,
        result: str | None,
    ):
        run = conn.execute(
            "UPDATE runs SET status = ?, result = ?, finished_at = ?"
            " WHERE id = ? AND status IN (?, ?) RETURNING task_id",
            (status, result, now(), run_id, *UNFINISHED),
        ).fetchone()
        if run is None:
            return
        if status == RunStatus.FAILED:
            self._add_log(conn, run_id, {"type": "error", "content": result})
        elif status == RunStatus.CANCELLED:
            log = {"type": "cancelled", "content": "Cancelled by the user"}
            self._add_log(conn, run_id, log)
        self._set_next_run(conn, run["task_id"])

    def list_unfinished_runs(self) -> list[str]:
        """Returns their IDs."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id FROM runs WHERE status IN (?, ?) ORDER BY rowid", UNFINISHED
            ).fetchall()
        return [row["id"] for row in rows]

    def end_interrupted_runs(self, reason: str):
        """Marks running runs as failed and cancelling ones as cancelled. Only for the
        worker, which does one run at a time. Delete their sandboxes first."""
        with self._transaction() as conn:
            runs = conn.execute(
                "SELECT id, status FROM runs WHERE status IN (?, ?)", UNFINISHED
            ).fetchall()
            for run in runs:
                if run["status"] == RunStatus.CANCELLING:
                    self._end(conn, run["id"], RunStatus.CANCELLED, None)
                else:
                    self._end(conn, run["id"], RunStatus.FAILED, reason)

    def is_cancelling(self, run_id: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM runs WHERE id = ? AND status = ?",
                (run_id, RunStatus.CANCELLING),
            ).fetchone()
        return row is not None

    def add_log(self, run_id: str, log: dict):
        with self._connect() as conn:
            self._add_log(conn, run_id, log)

    def _add_log(self, conn: sqlite3.Connection, run_id: str, log: dict):
        conn.execute(
            "INSERT INTO logs (run_id, log) VALUES (?, ?)",
            (run_id, json.dumps(redact_log(log) | {"created_at": now()})),
        )

    def get_logs(self, run_id: str, after: int = 0) -> list[dict]:
        """Returns the logs whose `seq` is greater than `after`, oldest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT rowid AS seq, log FROM logs WHERE run_id = ? AND rowid > ?"
                " ORDER BY rowid",
                (run_id, after),
            ).fetchall()
        return [json.loads(row["log"]) | {"seq": row["seq"]} for row in rows]


_PR_URL = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+")


def _find_pr_url(result: str | None) -> str | None:
    """The pull request the agent reported, if any. Other receipt data (branch, changed
    files, checks) isn't captured yet, so the UI marks it 'Not reported'."""
    if not result:
        return None
    match = _PR_URL.search(result)
    return match.group(0) if match else None


_RESULTS_BLOCK = re.compile(r"```results\s*\n(.*?)```", re.DOTALL)


def _find_results(result: str | None) -> list[dict]:
    """The generic outcomes the agent reported in a ```results block. Each has a title and
    value. Returns [] when absent or malformed, so the UI falls back to the plain text."""
    if not result:
        return []
    match = _RESULTS_BLOCK.search(result)
    if not match:
        return []
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return [
        {"title": str(item["title"]), "value": str(item["value"])}
        for item in data
        if isinstance(item, dict) and "title" in item and "value" in item
    ]
