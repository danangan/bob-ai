from bullmq import Queue as _Queue

CODING_TASK_JOB = "coding-task"


def bullmq_opts(db_url: str) -> dict:
    return {"backend": "postgres", "connection": db_url}


class Queue:
    def __init__(self, name: str, db_url: str):
        # bullmq's option TypedDicts don't declare `backend`
        self._queue = _Queue(name, bullmq_opts(db_url))  # ty: ignore[invalid-argument-type]

    async def add(self, job_name: str, payload: dict):
        await self._queue.add(job_name, payload)

    async def close(self):
        await self._queue.close()
