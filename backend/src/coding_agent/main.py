import logging
import shutil
import sys
from pathlib import Path

import uvicorn

from .core.agent.agent import Agent
from .core.agent.context import SandboxProviderProtocol
from .core.api.app import create_app
from .core.api.token import load_or_create_token
from .core.chats.store import ChatStore
from .core.config import Config
from .core.database.upgrade import needs_upgrade, upgrade
from .core.git.github import GitHubHelper
from .core.integrations.manager import IntegrationManager
from .core.integrations.registry import INTEGRATIONS
from .core.integrations.store import InstanceStore
from .core.llm import LLMClient, LLMUnavailableError, resolve_default_model
from .core.sandbox.lima import LimaSandboxProvider
from .core.sandbox.native import NativeSandboxProvider, NativeSandboxUnavailable
from .core.sandbox.workspace import WorkspaceSandboxProvider
from .core.settings.store import UserConfigStore, open_cipher, open_user_config_store
from .core.skills.extractor import SkillExtractor
from .core.skills.store import SkillStore
from .core.tasks.run_store import RunStore
from .core.tasks.store import TaskStore
from .core.variables.store import VariableStore
from .core.worker.run_process import execute_run
from .core.worker.worker import do_run, run_worker, worker_lock


def _load_config() -> Config:
    config = Config()
    logging.basicConfig(level=logging.DEBUG if config.debug else logging.INFO)
    return config


def _worker_lock_path(config: Config) -> Path:
    return config.database_path.with_suffix(".worker.lock")


def _upgrade_database(config: Config):
    """Not for runs, since the API and worker that started one may be older."""
    if needs_upgrade(config.database_path):
        # An older worker would keep using the old tables. This can take hours.
        with worker_lock(_worker_lock_path(config)):
            upgrade(config.database_path)


def _create_github_helper(
    config: Config, user_config_store: UserConfigStore
) -> GitHubHelper:
    return GitHubHelper(
        user_config_store.get_github,
        config.gh_author_name,
        config.gh_author_email,
    )


def _open_variable_store(config: Config) -> VariableStore:
    return VariableStore(config.database_path, open_cipher(config.database_path))


def _create_integration_manager(
    config: Config, variable_store: VariableStore
) -> IntegrationManager:
    return IntegrationManager(
        INTEGRATIONS, InstanceStore(config.database_path), variable_store
    )


def _create_sandbox_provider(
    user_config_store: UserConfigStore,
) -> SandboxProviderProtocol:
    sandbox = user_config_store.get().sandbox
    if not sandbox.enabled:
        return WorkspaceSandboxProvider()
    # Prefer the native macOS sandbox when its guest assets are configured. It still
    # needs an entitled host and a command channel (see sandbox/native.py); until then
    # Lima remains the working fallback. The Lima provider class is kept.
    if sandbox.kernel and sandbox.rootfs:
        kernel, rootfs = Path(sandbox.kernel), Path(sandbox.rootfs)
        if kernel.exists() and rootfs.exists():
            try:
                return NativeSandboxProvider(
                    kernel=kernel,
                    rootfs=rootfs,
                    initrd=Path(sandbox.initrd) if sandbox.initrd else None,
                )
            except NativeSandboxUnavailable:
                logging.getLogger(__name__).warning(
                    "Native sandbox unavailable; falling back to Lima"
                )
    return LimaSandboxProvider()


def _create_skill_extractor(
    config: Config, user_config_store: UserConfigStore, llm_client: LLMClient
) -> SkillExtractor:
    def get_model() -> str:
        try:
            return resolve_default_model(config.llm_model, llm_client.list_models())
        except LLMUnavailableError:
            return config.llm_model

    return SkillExtractor(
        user_config_store.get_llm, get_model, config.llm_context_window
    )


def api():
    config = _load_config()
    _upgrade_database(config)
    user_config_store = open_user_config_store(config.database_path)
    variable_store = _open_variable_store(config)
    llm_client = LLMClient(user_config_store.get_llm)
    app = create_app(
        task_store=TaskStore(config.database_path),
        run_store=RunStore(config.database_path),
        chat_store=ChatStore(config.database_path),
        user_config_store=user_config_store,
        variable_store=variable_store,
        integration_manager=_create_integration_manager(config, variable_store),
        skill_store=SkillStore(config.database_path),
        skill_extractor=_create_skill_extractor(config, user_config_store, llm_client),
        llm_client=llm_client,
        repository_lister=_create_github_helper(config, user_config_store),
        default_model=config.llm_model,
        api_token=load_or_create_token(),
        allowed_hosts=config.allowed_hosts,
        cors_origin_regex=config.cors_origin_regex,
    )
    uvicorn.run(app, host=config.host, port=config.port)


def _create_agent(config: Config) -> Agent:
    user_config_store = open_user_config_store(config.database_path)
    integration_manager = _create_integration_manager(
        config, _open_variable_store(config)
    )
    return Agent(
        get_llm_config=user_config_store.get_llm,
        model_name=config.llm_model,
        git_helper=_create_github_helper(config, user_config_store),
        context_window=config.llm_context_window,
        get_sandbox_provider=lambda: _create_sandbox_provider(user_config_store),
        debug_mode=config.debug,
        get_integration_tools=integration_manager.create_tools,
        get_skills=SkillStore(config.database_path).list_enabled,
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
    _upgrade_database(config)
    run_store = RunStore(config.database_path)
    run_worker(
        _worker_lock_path(config),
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
    if started := run_store.get_run_input(run_id):
        do_run(started, _create_agent(config), run_store)
