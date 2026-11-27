from contextlib import asynccontextmanager
from typing import Protocol

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from .models import TaskRequest
from .queue import CODING_TASK_JOB


class QueueProtocol(Protocol):
    async def add(self, job_name: str, payload: dict) -> None: ...

    async def close(self) -> None: ...


class TaskStoreProtocol(Protocol):
    def create_task(self, task: TaskRequest) -> str: ...

    def get_task(self, task_id: str) -> dict | None: ...

    def list_tasks(self, limit: int) -> list[dict]: ...

    def close(self) -> None: ...


def create_app(
    queue: QueueProtocol,
    task_store: TaskStoreProtocol,
    cors_origin_regex: str | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        await queue.close()
        task_store.close()

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=cors_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/healthz")
    def healthz():
        return {"status": "success"}

    # A task takes minutes, so a worker runs it and the client polls GET /tasks/{id}
    @app.post("/tasks", status_code=status.HTTP_202_ACCEPTED)
    async def create_task(task: TaskRequest):
        task_id = await run_in_threadpool(task_store.create_task, task)
        await queue.add(
            CODING_TASK_JOB, {"task_id": task_id, "task": task.model_dump()}
        )
        return {"id": task_id}

    @app.get("/tasks")
    def list_tasks(limit: int = Query(50, ge=1, le=200)):
        return task_store.list_tasks(limit)

    @app.get("/tasks/{task_id}")
    def get_task(task_id: str):
        task = task_store.get_task(task_id)
        if task is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return task

    return app
