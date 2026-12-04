import logging
from pathlib import Path

from .core.config import Config
from .core.database.upgrade import needs_upgrade, upgrade
from .core.git.github import GitHubHelper
from .core.integrations.manager import IntegrationManager
from .core.integrations.registry import INTEGRATIONS
from .core.integrations.store import InstanceStore
from .core.settings.store import UserConfigStore, open_cipher
from .core.variables.store import VariableStore
from .core.worker.worker import worker_lock


def load_config() -> Config:
    config = Config()
    logging.basicConfig(level=logging.DEBUG if config.debug else logging.INFO)
    return config


def worker_lock_path(config: Config) -> Path:
    return config.database_path.with_suffix(".worker.lock")


def upgrade_database(config: Config):
    """Not for runs, since the API and worker that started one may be older."""
    if needs_upgrade(config.database_path):
        # An older worker would keep using the old tables. This can take hours.
        with worker_lock(worker_lock_path(config)):
            upgrade(config.database_path)


def create_github_helper(
    config: Config, user_config_store: UserConfigStore
) -> GitHubHelper:
    return GitHubHelper(
        user_config_store.get_github,
        config.gh_author_name,
        config.gh_author_email,
    )


def open_variable_store(config: Config) -> VariableStore:
    return VariableStore(config.database_path, open_cipher(config.database_path))


def create_integration_manager(
    config: Config, variable_store: VariableStore
) -> IntegrationManager:
    return IntegrationManager(
        INTEGRATIONS, InstanceStore(config.database_path), variable_store
    )
