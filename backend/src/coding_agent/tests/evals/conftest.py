import pytest
from git_helper import GiteaHelper
from harness import OWNER

from coding_agent.core.agent.agent import Agent
from coding_agent.core.config import Config
from coding_agent.core.sandbox.lima import LimaSandboxProvider
from coding_agent.tests.utils.test_container import GiteaTestContainer

# Fixture repos are agent inputs, not tests of this project.
collect_ignore = ["repo_fixtures"]


@pytest.fixture(scope="session")
def gitea():
    container = GiteaTestContainer()
    yield container
    container.stop()


@pytest.fixture(scope="session")
def agent(gitea: GiteaTestContainer) -> Agent:
    config = Config()
    port = gitea.get_url().rsplit(":", 1)[1]
    # git runs inside the Lima VM, the API calls run on the host
    git_base_url = f"http://host.lima.internal:{port}"

    git_helper = GiteaHelper(gitea, OWNER, git_base_url)
    sandbox_provider = LimaSandboxProvider()

    return Agent(
        provider=config.llm_provider,
        model_name=config.llm_model,
        llm_api_url=config.llm_base_url,
        llm_api_key=config.llm_api_key.get_secret_value(),
        max_model_calls=config.max_model_calls,
        context_window=config.llm_context_window,
        git_helper=git_helper,
        sandbox_provider=sandbox_provider,
        git_base_url=git_base_url,
        api_base_url=f"{gitea.get_url()}/api/v1",
    )
