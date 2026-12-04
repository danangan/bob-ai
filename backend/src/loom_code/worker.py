import shutil
import sys

from .bootstrap import (
    create_github_helper,
    create_integration_manager,
    load_config,
    open_variable_store,
    upgrade_database,
    worker_lock_path,
)
from .core.agent.agent import Agent
from .core.agent.context import SandboxProviderProtocol
from .core.chats.store import ChatStore
from .core.config import Config
from .core.llm import LLMClient
from .core.sandbox.lima import LimaSandboxProvider
from .core.sandbox.workspace import WorkspaceSandboxProvider
from .core.settings.store import UserConfigStore, open_user_config_store
from .core.skills.store import SkillStore
from .core.tasks.run_store import RunStore
from .core.worker.run_process import execute_run
from .core.worker.worker import do_run, run_worker


def _create_sandbox_provider(
    user_config_store: UserConfigStore,
) -> SandboxProviderProtocol:
    sandbox = user_config_store.get().sandbox
    if not sandbox.enabled:
        return WorkspaceSandboxProvider()
    return LimaSandboxProvider()


def _create_agent(config: Config) -> Agent:
    user_config_store = open_user_config_store(config.database_path)
    integration_manager = create_integration_manager(
        config, open_variable_store(config)
    )
    return Agent(
        get_llm_config=user_config_store.get_llm,
        get_default_model=LLMClient(user_config_store.get_llm).get_default_model,
        git_helper=create_github_helper(config, user_config_store),
        context_window=config.llm_context_window,
        get_sandbox_provider=lambda: _create_sandbox_provider(user_config_store),
        debug_mode=config.debug,
        get_integration_tools=integration_manager.create_tools,
        get_skills=SkillStore(config.database_path).list_enabled,
    )


def _run_command(run_id: str) -> list[str]:
    # The packaged app's executable is the sidecar
    sidecar = [] if getattr(sys, "frozen", False) else ["-m", "loom_code.sidecar"]
    return [sys.executable, *sidecar, "run", run_id]


def _discard_sandbox(id: str):
    # Whatever the sandbox setting, which may have changed since it was created
    if shutil.which("limactl"):
        LimaSandboxProvider().discard(id)


def worker():
    config = load_config()
    upgrade_database(config)
    run_store = RunStore(config.database_path)
    run_worker(
        worker_lock_path(config),
        _create_agent(config),
        run_store,
        ChatStore(config.database_path),
        lambda run: execute_run(
            run.id,
            _run_command(run.id),
            run_store,
            _discard_sandbox,
            run.timeout_minutes,
        ),
        _discard_sandbox,
    )


def run(run_id: str):
    """Does a run the worker has started."""
    config = load_config()
    run_store = RunStore(config.database_path)
    if started := run_store.get_run_input(run_id):
        do_run(started, _create_agent(config), run_store)
