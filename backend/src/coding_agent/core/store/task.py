import uuid

from ..models import TaskRequest, TaskStatus
from ..schedule import next_run
from .sqlite import now, to_text
from .task_db import TaskDatabase

COLUMNS = (
    "id, instruction, repo, base_branch, model, status, schedule, timezone,"
    " next_run_at, created_at, updated_at"
)


class TaskStore(TaskDatabase):
    """Stores tasks. RunStore runs the pending and due ones."""

    def create_task(self, task: TaskRequest) -> str:
        task_id = str(uuid.uuid4())
        created_at = now()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO tasks (id, instruction, repo, base_branch, model, status,"
                " schedule, timezone, next_run_at, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    task_id,
                    task.instruction,
                    task.repo,
                    task.base_branch,
                    task.model,
                    TaskStatus.SCHEDULED if task.schedule else TaskStatus.PENDING,
                    task.schedule,
                    task.timezone if task.schedule else None,
                    to_text(next_run(task.schedule, task.timezone))
                    if task.schedule
                    else None,
                    created_at,
                    created_at,
                ),
            )
        return task_id

    def get_task(self, task_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        return dict(row) if row else None

    def list_tasks(self, limit: int, offset: int = 0) -> dict:
        """Returns a page of tasks, newest first, and the total number of tasks."""
        return self._get_page(
            COLUMNS, "tasks", "created_at DESC, rowid DESC", limit, offset
        )

    def cancel_task(self, task_id: str) -> bool:
        """Takes a pending task out of the queue, or asks the worker to cancel its run.
        Returns False if it's neither pending nor running. Schedules continue."""
        # Locks the DB first, so a worker can't start or finish a run in between
        with self._transaction() as conn:
            task = conn.execute(
                "SELECT status, schedule FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
            if task is None:
                return False
            if task["status"] == TaskStatus.PENDING:
                latest = conn.execute(
                    "SELECT status FROM runs WHERE task_id = ?"
                    " ORDER BY started_at DESC, rowid DESC LIMIT 1",
                    (task_id,),
                ).fetchone()
                if latest:
                    status = latest["status"]
                elif task["schedule"]:
                    status = TaskStatus.SCHEDULED
                else:
                    status = TaskStatus.CANCELLED
            elif task["status"] in (TaskStatus.RUNNING, TaskStatus.CANCELLING):
                status = TaskStatus.CANCELLING
                conn.execute(
                    "UPDATE runs SET status = ? WHERE task_id = ? AND status = ?",
                    (status, task_id, TaskStatus.RUNNING),
                )
            else:
                return False
            conn.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (status, now(), task_id),
            )
        return True

    def retry_task(self, task_id: str) -> bool:
        """Queues another run of a failed or cancelled task. Returns False if it's
        neither."""
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tasks SET status = ?, updated_at = ?"
                " WHERE id = ? AND status IN (?, ?)",
                (
                    TaskStatus.PENDING,
                    now(),
                    task_id,
                    TaskStatus.FAILED,
                    TaskStatus.CANCELLED,
                ),
            )
        return cur.rowcount > 0

    def delete_task(self, task_id: str) -> bool:
        """Also deletes its runs and logs. Returns False if the task doesn't exist or is
        running."""
        # One statement, so a worker can't start the task between check and delete
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM tasks WHERE id = ? AND status NOT IN (?, ?)",
                (task_id, TaskStatus.RUNNING, TaskStatus.CANCELLING),
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "DELETE FROM logs WHERE id IN (SELECT id FROM runs WHERE task_id = ?)",
                (task_id,),
            )
            conn.execute("DELETE FROM runs WHERE task_id = ?", (task_id,))
        return True
