import json
import uuid

from ..database.sqlite import contains, now, to_text
from .database import STATUS, TaskDatabase
from .models import RunStatus, TaskRequest, TaskStatus
from .schedule import next_run

COLUMNS = (
    f"id, title, instruction, system_prompt, repo, repos, model, timeout_minutes,"
    f" {STATUS} AS status,"
    " schedule, timezone, next_run_at, created_at, updated_at"
)


class TaskStore(TaskDatabase):
    """Stores tasks. RunStore runs the queued and due ones."""

    def create_task(self, task: TaskRequest) -> str:
        task_id = str(uuid.uuid4())
        created_at = now()
        fields = _editable_fields(task) | {
            "id": task_id,
            "queued": task.schedule is None,
            "created_at": created_at,
            "updated_at": created_at,
        }
        with self._connect() as conn:
            conn.execute(
                f"INSERT INTO tasks ({', '.join(fields)})"
                f" VALUES ({', '.join('?' * len(fields))})",
                tuple(fields.values()),
            )
        return task_id

    def update_task(self, task_id: str, task: TaskRequest) -> bool:
        """Replaces what the task's next run does. A run in progress continues, and
        then the new schedule decides the next one. Returns False if it doesn't exist."""
        fields = _editable_fields(task) | {"updated_at": now()}
        with self._connect() as conn:
            cur = conn.execute(
                f"UPDATE tasks SET {', '.join(f'{name} = ?' for name in fields)}"
                " WHERE id = ?",
                (*fields.values(), task_id),
            )
        return cur.rowcount > 0

    def get_task(self, task_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        return _parse_repos(dict(row)) if row else None

    def list_tasks(
        self,
        limit: int,
        offset: int = 0,
        search: str = "",
        status: TaskStatus | None = None,
        scheduled: bool | None = None,
    ) -> dict:
        """Returns a page of matching tasks, newest first, and the total number of them.
        Searches the title, instruction and repo."""
        page = self._get_page(
            COLUMNS,
            f"tasks WHERE {contains('title', 'instruction', 'repo')}"
            f" AND (? IS NULL OR {STATUS} = ?)"
            " AND (? IS NULL OR (schedule IS NOT NULL) = ?)",
            "created_at DESC, rowid DESC",
            limit,
            offset,
            (search, search, search, status, status, scheduled, scheduled),
        )
        page["items"] = [_parse_repos(item) for item in page["items"]]
        return page

    def cancel_task(self, task_id: str) -> bool:
        """Takes a pending task out of the queue, or asks the worker to cancel its run.
        Returns False if it's neither pending nor running. Schedules continue."""
        # Locks the DB first, so a worker can't start or finish a run in between
        with self._transaction() as conn:
            changed = (
                conn.execute(
                    "UPDATE tasks SET queued = 0 WHERE id = ? AND queued", (task_id,)
                ).rowcount
                or conn.execute(
                    "UPDATE runs SET status = ?1"
                    " WHERE task_id = ?2 AND status IN (?1, ?3)",
                    (RunStatus.CANCELLING, task_id, RunStatus.RUNNING),
                ).rowcount
            )
            if changed:
                conn.execute(
                    "UPDATE tasks SET updated_at = ? WHERE id = ?", (now(), task_id)
                )
        return changed > 0

    def retry_task(self, task_id: str) -> bool:
        """Queues another run of a finished task, including a successful one. Returns
        False if it's still running, cancelling or already queued."""
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tasks SET queued = 1, updated_at = ?"
                f" WHERE id = ? AND {STATUS} NOT IN (?, ?, ?)",
                (
                    now(),
                    task_id,
                    TaskStatus.RUNNING,
                    TaskStatus.CANCELLING,
                    TaskStatus.PENDING,
                ),
            )
        return cur.rowcount > 0

    def delete_task(self, task_id: str) -> bool:
        """Also deletes its runs and logs. Returns False if the task doesn't exist or is
        running."""
        # One statement, so a worker can't start the task between check and delete
        with self._connect() as conn:
            cur = conn.execute(
                f"DELETE FROM tasks WHERE id = ? AND {STATUS} NOT IN (?, ?)",
                (task_id, TaskStatus.RUNNING, TaskStatus.CANCELLING),
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "DELETE FROM logs WHERE run_id IN"
                " (SELECT id FROM runs WHERE task_id = ?)",
                (task_id,),
            )
            conn.execute("DELETE FROM runs WHERE task_id = ?", (task_id,))
        return True


def _editable_fields(task: TaskRequest) -> dict:
    return {
        "title": task.title,
        "instruction": task.instruction,
        "system_prompt": task.system_prompt,
        "repo": task.repo,
        "repos": json.dumps(task.repos),
        # Unused: the agent works from each repository's default branch
        "base_branch": None,
        "model": task.model,
        "timeout_minutes": task.timeout_minutes,
        "schedule": task.schedule,
        "timezone": task.timezone if task.schedule else None,
        "next_run_at": to_text(next_run(task.schedule, task.timezone))
        if task.schedule
        else None,
    }


def _parse_repos(task: dict) -> dict:
    task["repos"] = json.loads(task["repos"])
    return task
