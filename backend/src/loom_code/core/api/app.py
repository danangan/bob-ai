from typing import Protocol

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from ...version import VERSION
from ..chats.api import ChatStoreProtocol, create_chat_router
from ..git.github import GitHubUnavailableError
from ..git.models import Repository
from ..integrations.api import IntegrationManagerProtocol, create_integration_router
from ..llm import LLMNotConfiguredError, LLMUnavailableError, pick_default_model
from ..settings.api import UserConfigStoreProtocol, create_config_router
from ..settings.models import ModelList
from ..skills.api import SkillExtractorProtocol, SkillStoreProtocol, create_skill_router
from ..tasks.api import RunStoreProtocol, TaskStoreProtocol, create_task_router
from ..variables.api import VariableStoreProtocol, create_variable_router
from .token import create_token_check


class LLMClientProtocol(Protocol):
    def list_models(self) -> list[str]: ...

    def get_default_model(self) -> str: ...


class RepositoryListerProtocol(Protocol):
    def list_repositories(self) -> list[Repository]: ...


def create_app(
    task_store: TaskStoreProtocol,
    run_store: RunStoreProtocol,
    chat_store: ChatStoreProtocol,
    user_config_store: UserConfigStoreProtocol,
    variable_store: VariableStoreProtocol,
    integration_manager: IntegrationManagerProtocol,
    skill_store: SkillStoreProtocol,
    skill_extractor: SkillExtractorProtocol,
    llm_client: LLMClientProtocol,
    repository_lister: RepositoryListerProtocol,
    api_token: str,
    allowed_hosts: list[str],
    cors_origin_regex: str | None = None,
) -> FastAPI:
    def model_for_chat() -> str:
        # A chat replies right away, so it can't wait for the LLM server
        try:
            return llm_client.get_default_model()
        except LLMUnavailableError as e:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Can't reach the LLM provider. Please check your settings.",
            ) from e

    def model_for_task() -> str | None:
        # None: the agent picks the LLM server's default when the task runs
        try:
            return llm_client.get_default_model()
        except LLMUnavailableError:
            return None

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
    router.include_router(create_chat_router(chat_store, model_for_chat))
    router.include_router(create_config_router(user_config_store))
    router.include_router(create_variable_router(variable_store))
    router.include_router(create_integration_router(integration_manager))
    router.include_router(create_skill_router(skill_store, skill_extractor))
    router.include_router(create_task_router(task_store, run_store, model_for_task))

    @router.get("/models")
    def list_models() -> ModelList:
        # Also the health check: it reaches the LLM server with the saved key
        try:
            models = llm_client.list_models()
        except LLMUnavailableError as e:
            problem = (
                "not_configured"
                if isinstance(e, LLMNotConfiguredError)
                else "unreachable"
            )
            return ModelList(
                default=None,
                models=[],
                error=f"Could not list models: {e}",
                problem=problem,
            )
        return ModelList(default=pick_default_model(models), models=models)

    @router.get("/repos")
    def list_repositories() -> list[Repository]:
        try:
            return repository_lister.list_repositories()
        except GitHubUnavailableError as e:
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"Could not list repositories: {e}"
            ) from e

    # Last, since it copies the router's routes
    app.include_router(router)
    return app
