import asyncio
import logging

import uvicorn

from .core.agent.agent import Agent
from .core.api import create_app
from .core.config import Config
from .core.git.github import GitHubHelper
from .core.llm import LLMClient
from .core.queue import Queue
from .core.sandbox.lima import LimaSandboxProvider
from .core.task import TaskStore
from .core.worker import run_worker


def _load_config() -> Config:
    config = Config()
    logging.basicConfig(level=logging.DEBUG if config.debug else logging.INFO)
    return config


def _create_github_helper(config: Config) -> GitHubHelper:
    return GitHubHelper(
        config.gh_app_client_id,
        config.gh_app_private_key_path,
        config.gh_author_name,
        config.gh_author_email,
    )


def api():
    config = _load_config()
    app = create_app(
        queue=Queue(config.queue_name, config.database_url),
        task_store=TaskStore(config.database_url),
        llm_client=LLMClient(
            config.llm_provider,
            config.llm_base_url,
            config.llm_api_key.get_secret_value(),
        ),
        repository_lister=_create_github_helper(config),
        default_model=config.llm_model,
        cors_origin_regex=config.cors_origin_regex,
    )
    uvicorn.run(app, host=config.host, port=config.port)


def worker():
    config = _load_config()
    agent = Agent(
        provider=config.llm_provider,
        model_name=config.llm_model,
        llm_api_url=config.llm_base_url,
        llm_api_key=config.llm_api_key.get_secret_value(),
        git_helper=_create_github_helper(config),
        max_model_calls=config.max_model_calls,
        context_window=config.llm_context_window,
        sandbox_provider=LimaSandboxProvider(),
        debug_mode=config.debug,
    )
    asyncio.run(
        run_worker(
            config.queue_name,
            config.database_url,
            agent,
            TaskStore(config.database_url),
        )
    )
