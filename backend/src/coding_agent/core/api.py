from typing import Protocol

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from ..version import VERSION
from .api_token import create_token_check
from .chat_api import ChatStoreProtocol, create_chat_router
from .git.github import GitHubUnavailableError
from .llm import LLMUnavailableError, resolve_default_model
from .models import (
    GitHubConfig,
    GitHubConfigUpdate,
    LLMConfig,
    LLMConfigUpdate,
    ModelList,
    Repository,
    SandboxConfig,
    TaskRequest,
    UserConfig,
    UserConfigPublic,
)
from .store.run import RunInput


class TaskStoreProtocol(Protocol):
    def create_task(self, task: TaskRequest) -> str: ...

    def get_task(self, task_id: str) -> dict | None: ...

    def list_tasks(self, limit: int, offset: int) -> dict: ...

    def retry_task(self, task_id: str) -> bool: ...

    def cancel_task(self, task_id: str) -> bool: ...

    def delete_task(self, task_id: str) -> bool: ...


class RunStoreProtocol(Protocol):
    def get_run_input(self, run_id: str) -> RunInput | None: ...

    def list_runs(self, task_id: str, limit: int, offset: int) -> dict: ...

    def get_logs(self, run_id: str, after: int) -> list[dict]: ...


class UserConfigStoreProtocol(Protocol):
    def get(self) -> UserConfig: ...

    def save_llm(self, llm: LLMConfig) -> None: ...

    def save_github(self, github: GitHubConfig) -> None: ...

    def save_sandbox(self, sandbox: SandboxConfig) -> None: ...


class LLMClientProtocol(Protocol):
    def list_models(self) -> list[str]: ...


class RepositoryListerProtocol(Protocol):
    def list_repositories(self) -> list[Repository]: ...


def create_app(
    task_store: TaskStoreProtocol,
    run_store: RunStoreProtocol,
    chat_store: ChatStoreProtocol,
    user_config_store: UserConfigStoreProtocol,
    llm_client: LLMClientProtocol,
    repository_lister: RepositoryListerProtocol,
    default_model: str,
    api_token: str,
    allowed_hosts: list[str],
    cors_origin_regex: str | None = None,
) -> FastAPI:
    def get_default_model() -> str:
        try:
            return resolve_default_model(default_model, llm_client.list_models())
        except LLMUnavailableError:
            return default_model

    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=cors_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Blocks DNS rebinding. Without it, a website could use this API, which can run
    # commands on this computer when the sandbox is off.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

    # Only says that it's running, so it doesn't need the token
    @app.get("/healthz")
    def healthz():
        return {"status": "success", "version": VERSION}

    router = APIRouter(dependencies=[Depends(create_token_check(api_token))])
    router.include_router(create_chat_router(chat_store, get_default_model))

    @router.get("/config", response_model=UserConfigPublic)
    def get_config() -> UserConfig:
        return user_config_store.get()

    @router.put("/config/llm", status_code=status.HTTP_204_NO_CONTENT)
    def update_llm_config(update: LLMConfigUpdate):
        if update.api_key is not None:
            user_config_store.save_llm(
                LLMConfig(api_url=update.api_url, api_key=update.api_key)
            )
            return
        # Reusing the key for a new URL would let anyone who can reach this API send
        # the key to their own server
        saved = user_config_store.get().llm
        if saved is None or saved.api_url != update.api_url:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Enter the API key, which is required for a new URL",
            )

    @router.put("/config/github", status_code=status.HTTP_204_NO_CONTENT)
    def update_github_config(update: GitHubConfigUpdate):
        private_key = update.app_private_key
        if private_key is None:
            saved = user_config_store.get().github
            if saved is None:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "Enter the private key"
                )
            private_key = saved.app_private_key
        user_config_store.save_github(
            GitHubConfig(
                app_client_id=update.app_client_id, app_private_key=private_key
            )
        )

    @router.put("/config/sandbox", status_code=status.HTTP_204_NO_CONTENT)
    def update_sandbox_config(sandbox: SandboxConfig):
        user_config_store.save_sandbox(sandbox)

    @router.get("/models")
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

    @router.get("/repos")
    def list_repositories() -> list[Repository]:
        try:
            return repository_lister.list_repositories()
        except GitHubUnavailableError as e:
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"Could not list repositories: {e}"
            ) from e

    # A task takes minutes, so a worker runs it and the client polls GET /tasks/{id}
    @router.post("/tasks", status_code=status.HTTP_202_ACCEPTED)
    def create_task(task: TaskRequest):
        # Record the default now so a later config change doesn't affect queued tasks
        if task.model is None:
            task = task.model_copy(update={"model": get_default_model()})
        return {"id": task_store.create_task(task)}

    @router.get("/tasks")
    def list_tasks(limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0)):
        return task_store.list_tasks(limit, offset)

    @router.get("/tasks/{task_id}")
    def get_task(task_id: str):
        task = task_store.get_task(task_id)
        if task is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return task

    @router.get("/tasks/{task_id}/runs")
    def list_runs(
        task_id: str,
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ):
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return run_store.list_runs(task_id, limit, offset)

    @router.get("/runs/{run_id}/logs")
    def get_run_logs(
        run_id: str,
        after: int = Query(0, ge=0, description="Only return logs after this `seq`"),
    ):
        if run_store.get_run_input(run_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return run_store.get_logs(run_id, after)

    @router.post("/tasks/{task_id}/retry", status_code=status.HTTP_202_ACCEPTED)
    def retry_task(task_id: str):
        if task_store.retry_task(task_id):
            return
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Only a failed or cancelled task can be retried"
        )

    # The worker stops a running task, so the client polls until it's cancelled
    @router.post("/tasks/{task_id}/cancel", status_code=status.HTTP_202_ACCEPTED)
    def cancel_task(task_id: str):
        if task_store.cancel_task(task_id):
            return
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Only a pending or running task can be cancelled"
        )

    @router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: str):
        if task_store.delete_task(task_id):
            return
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        raise HTTPException(status.HTTP_409_CONFLICT, "A running task can't be deleted")

    # Last, since it copies the router's routes
    app.include_router(router)
    return app
