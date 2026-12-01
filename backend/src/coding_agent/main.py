import logging
import shutil
import sys

import uvicorn

from .core.agent.agent import Agent
from .core.agent.context import SandboxProviderProtocol
from .core.api import create_app
from .core.api_token import load_or_create_token
from .core.config import Config
from .core.git.github import GitHubHelper
from .core.llm import LLMClient
from .core.run_process import execute_run
from .core.sandbox.lima import LimaSandboxProvider
from .core.sandbox.workspace import WorkspaceSandboxProvider
from .core.store.chat import ChatStore
from .core.store.run import RunStore
from .core.store.task import TaskStore
from .core.store.user_config import UserConfigStore, open_user_config_store
from .core.worker import do_run, run_worker


def _load_config() -> Config:
    config = Config()
    logging.basicConfig(level=logging.DEBUG if config.debug else logging.INFO)
    return config


def _create_github_helper(
    config: Config, user_config_store: UserConfigStore
) -> GitHubHelper:
    return GitHubHelper(
        user_config_store.get_github,
        config.gh_author_name,
        config.gh_author_email,
    )


def _create_sandbox_provider(
    user_config_store: UserConfigStore,
) -> SandboxProviderProtocol:
    if user_config_store.get().sandbox.enabled:
        return LimaSandboxProvider()
    return WorkspaceSandboxProvider()


def api():
    config = _load_config()
    user_config_store = open_user_config_store(config.database_path)
    app = create_app(
        task_store=TaskStore(config.database_path),
        run_store=RunStore(config.database_path),
        chat_store=ChatStore(config.database_path),
        user_config_store=user_config_store,
        llm_client=LLMClient(user_config_store.get_llm),
        repository_lister=_create_github_helper(config, user_config_store),
        default_model=config.llm_model,
        api_token=load_or_create_token(),
        allowed_hosts=config.allowed_hosts,
        cors_origin_regex=config.cors_origin_regex,
    )
    uvicorn.run(app, host=config.host, port=config.port)


def _create_agent(config: Config) -> Agent:
    user_config_store = open_user_config_store(config.database_path)
    return Agent(
        get_llm_config=user_config_store.get_llm,
        model_name=config.llm_model,
        git_helper=_create_github_helper(config, user_config_store),
        context_window=config.llm_context_window,
        get_sandbox_provider=lambda: _create_sandbox_provider(user_config_store),
        debug_mode=config.debug,
    )


def _run_command(run_id: str) -> list[str]:
    # The packaged app's executable is the sidecar
    sidecar = [] if getattr(sys, "frozen", False) else ["-m", "coding_agent.sidecar"]
    return [sys.executable, *sidecar, "run", run_id]


def _discard_sandbox(id: str):
    # Whatever the sandbox setting, which may have changed since it was created
    if shutil.which("limactl"):
        LimaSandboxProvider().discard(id)


def worker():
    config = _load_config()
    run_store = RunStore(config.database_path)
    run_worker(
        config.database_path.with_suffix(".worker.lock"),
        _create_agent(config),
        run_store,
        ChatStore(config.database_path),
        lambda run: execute_run(
            run.id, _run_command(run.id), run_store, _discard_sandbox
        ),
        _discard_sandbox,
    )


def run(run_id: str):
    """Does a run the worker has started."""
    config = _load_config()
    run_store = RunStore(config.database_path)
    if started := run_store.get_run(run_id):
        do_run(started, _create_agent(config), run_store)
