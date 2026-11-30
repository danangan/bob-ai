from contextlib import asynccontextmanager
from typing import Protocol

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from .git.github import GitHubUnavailableError
from .llm import LLMUnavailableError, resolve_default_model
from .models import ModelList, Repository, TaskRequest
from .queue import CODING_TASK_JOB


class QueueProtocol(Protocol):
    async def add(self, job_name: str, payload: dict) -> None: ...

    async def close(self) -> None: ...


class TaskStoreProtocol(Protocol):
    def create_task(self, task: TaskRequest) -> str: ...

    def get_task(self, task_id: str) -> dict | None: ...

    def list_tasks(self, limit: int) -> list[dict]: ...

    def delete_task(self, task_id: str) -> bool: ...

    def close(self) -> None: ...


class LLMClientProtocol(Protocol):
    def list_models(self) -> list[str]: ...

    def close(self) -> None: ...


class RepositoryListerProtocol(Protocol):
    def list_repositories(self) -> list[Repository]: ...


def create_app(
    queue: QueueProtocol,
    task_store: TaskStoreProtocol,
    llm_client: LLMClientProtocol,
    repository_lister: RepositoryListerProtocol,
    default_model: str,
    cors_origin_regex: str | None = None,
) -> FastAPI:
    def get_default_model() -> str:
        try:
            return resolve_default_model(default_model, llm_client.list_models())
        except LLMUnavailableError:
            return default_model

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        await queue.close()
        task_store.close()
        llm_client.close()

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

    @app.get("/models")
    def list_models() -> ModelList:
        try:
            models = llm_client.list_models()
        except LLMUnavailableError as e:
            # Not a 502, so the UI can still show the default
            return ModelList(
                default=default_model, models=[], error=f"Could not list models: {e}"
            )
        return ModelList(
            default=resolve_default_model(default_model, models), models=models
        )

    @app.get("/repos")
    def list_repositories() -> list[Repository]:
        try:
            return repository_lister.list_repositories()
        except GitHubUnavailableError as e:
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"Could not list repositories: {e}"
            ) from e

    # A task takes minutes, so a worker runs it and the client polls GET /tasks/{id}
    @app.post("/tasks", status_code=status.HTTP_202_ACCEPTED)
    async def create_task(task: TaskRequest):
        # Record the default now so a later config change doesn't affect queued tasks
        if task.model is None:
            model = await run_in_threadpool(get_default_model)
            task = task.model_copy(update={"model": model})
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

    @app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: str):
        if task_store.delete_task(task_id):
            return
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        raise HTTPException(status.HTTP_409_CONFLICT, "A running task can't be deleted")

    return app
