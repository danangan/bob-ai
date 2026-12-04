import uvicorn

from .bootstrap import (
    create_github_helper,
    create_integration_manager,
    load_config,
    open_variable_store,
    upgrade_database,
)
from .core.api.app import create_app
from .core.api.token import load_or_create_token
from .core.chats.store import ChatStore
from .core.config import Config
from .core.llm import LLMClient
from .core.settings.store import UserConfigStore, open_user_config_store
from .core.skills.extractor import SkillExtractor
from .core.skills.store import SkillStore
from .core.tasks.run_store import RunStore
from .core.tasks.store import TaskStore


def _create_skill_extractor(
    config: Config, user_config_store: UserConfigStore, llm_client: LLMClient
) -> SkillExtractor:
    return SkillExtractor(
        user_config_store.get_llm,
        llm_client.get_default_model,
        config.llm_context_window,
    )


def api():
    config = load_config()
    upgrade_database(config)
    user_config_store = open_user_config_store(config.database_path)
    variable_store = open_variable_store(config)
    llm_client = LLMClient(user_config_store.get_llm)
    app = create_app(
        task_store=TaskStore(config.database_path),
        run_store=RunStore(config.database_path),
        chat_store=ChatStore(config.database_path),
        user_config_store=user_config_store,
        variable_store=variable_store,
        integration_manager=create_integration_manager(config, variable_store),
        skill_store=SkillStore(config.database_path),
        skill_extractor=_create_skill_extractor(config, user_config_store, llm_client),
        llm_client=llm_client,
        repository_lister=create_github_helper(config, user_config_store),
        api_token=load_or_create_token(),
        allowed_hosts=config.allowed_hosts,
        cors_origin_regex=config.cors_origin_regex,
    )
    uvicorn.run(app, host=config.host, port=config.port)
