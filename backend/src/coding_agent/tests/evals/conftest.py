from pathlib import Path

import pytest
from git_helper import GiteaHelper
from harness import OWNER
from settings import AgentLLMSettings

from coding_agent.core.agent.agent import Agent
from coding_agent.core.config import Config
from coding_agent.core.sandbox.lima import LimaSandboxProvider
from coding_agent.core.store.user_config import (
    UserConfigStore,
    open_user_config_store,
)
from coding_agent.tests.utils.test_container import GiteaTestContainer

# Fixture repos are agent inputs, not tests of this project.
collect_ignore = ["repo_fixtures"]


@pytest.fixture(scope="session")
def gitea():
    with GiteaTestContainer() as container:
        yield container


@pytest.fixture(scope="session")
def user_config_store(test_database_path: Path) -> UserConfigStore:
    """Has the LLM server from .env, instead of the one in the app."""
    store = open_user_config_store(test_database_path)
    store.save_llm(AgentLLMSettings().to_config())
    return store


@pytest.fixture(scope="session")
def agent(user_config_store: UserConfigStore, gitea: GiteaTestContainer) -> Agent:
    config = Config()
    port = gitea.get_url().rsplit(":", 1)[1]
    # git runs inside the Lima VM, the API calls run on the host
    git_base_url = f"http://host.lima.internal:{port}"

    git_helper = GiteaHelper(gitea, OWNER, git_base_url)
    # Always isolated, whatever the app's sandbox setting
    sandbox_provider = LimaSandboxProvider()

    return Agent(
        get_llm_config=user_config_store.get_llm,
        model_name=config.llm_model,
        context_window=config.llm_context_window,
        git_helper=git_helper,
        get_sandbox_provider=lambda: sandbox_provider,
        git_base_url=git_base_url,
        api_base_url=f"{gitea.get_url()}/api/v1",
    )
