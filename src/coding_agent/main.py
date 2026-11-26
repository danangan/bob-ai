import logging

import uvicorn

from .agent.agent import Agent
from .agent.config import Config
from .agent.github import GitHubHelper
from .api import create_api_server


def main():
    logging.basicConfig(level=logging.INFO)

    config = Config()

    if config.debug:
        logging.basicConfig(level=logging.DEBUG)

    agent = Agent(
        provider=config.llm_provider,
        model_name=config.llm_model,
        llm_api_url=config.llm_base_url,
        llm_api_key=config.llm_api_key.get_secret_value(),
        gh_author_name=config.git_author_name,
        gh_author_email=config.gh_author_email,
        gh_key_path=config.gh_app_private_key_path,
        max_model_calls=config.max_model_calls,
        debug_mode=config.debug
    )

    uvicorn.run(create_api_server(agent), host=config.host, port=config.port)

if __name__ == "__main__":
    main()
