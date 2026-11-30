import uuid

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .models import TaskRequest, TaskStatus

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    instruction TEXT NOT NULL,
    repo TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    model TEXT,
    status TEXT NOT NULL,
    result TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS model TEXT;
"""


class TaskStore:
    def __init__(self, db_url: str):
        self._pool = ConnectionPool(db_url, open=True)
        with self._pool.connection() as conn:
            conn.execute(SCHEMA)

    def create_task(self, task: TaskRequest) -> str:
        task_id = str(uuid.uuid4())
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO tasks (id, instruction, repo, base_branch, model, status)"
                " VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    task_id,
                    task.instruction,
                    task.repo,
                    task.base_branch,
                    task.model,
                    TaskStatus.PENDING,
                ),
            )
        return task_id

    def get_task(self, task_id: str) -> dict | None:
        with self._pool.connection() as conn:
            cur = conn.cursor(row_factory=dict_row)
            return cur.execute(
                "SELECT * FROM tasks WHERE id = %s", (task_id,)
            ).fetchone()

    def list_tasks(self, limit: int) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.cursor(row_factory=dict_row)
            return cur.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT %s", (limit,)
            ).fetchall()

    def update_task(
        self, task_id: str, status: TaskStatus, result: str | None = None
    ) -> bool:
        """Returns False if the task doesn't exist."""
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE tasks SET status = %s, result = %s, updated_at = now() WHERE id = %s",
                (status, result, task_id),
            )
        return cur.rowcount > 0

    def delete_task(self, task_id: str) -> bool:
        """Returns False if the task doesn't exist or is running."""
        # One statement, so a worker can't start the task between check and delete
        with self._pool.connection() as conn:
            cur = conn.execute(
                "DELETE FROM tasks WHERE id = %s AND status <> %s",
                (task_id, TaskStatus.RUNNING),
            )
        return cur.rowcount > 0

    def close(self):
        self._pool.close()
