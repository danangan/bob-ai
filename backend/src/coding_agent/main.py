import asyncio
import logging

import uvicorn

from .libs.agent.agent import Agent
from .libs.agent.lima import LimaSandboxProvider
from .libs.api import create_app
from .libs.config import Config
from .libs.queue import Queue
from .libs.task import TaskStore
from .libs.worker import run_worker


def _load_config() -> Config:
    config = Config()
    logging.basicConfig(level=logging.DEBUG if config.debug else logging.INFO)
    return config


def api():
    config = _load_config()
    app = create_app(
        queue=Queue(config.queue_name, config.database_url),
        task_store=TaskStore(config.database_url),
    )
    uvicorn.run(app, host=config.host, port=config.port)


def worker():
    config = _load_config()
    agent = Agent(
        provider=config.llm_provider,
        model_name=config.llm_model,
        llm_api_url=config.llm_base_url,
        llm_api_key=config.llm_api_key.get_secret_value(),
        gh_app_client_id=config.gh_app_client_id,
        gh_author_name=config.gh_author_name,
        gh_author_email=config.gh_author_email,
        gh_key_path=config.gh_app_private_key_path,
        max_model_calls=config.max_model_calls,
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
