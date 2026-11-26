from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE)

    # LLM API
    llm_provider: str
    llm_api_key: SecretStr
    llm_base_url: str
    llm_model: str

    # Github
    gh_app_client_id: str
    gh_app_private_key_path: Path
    gh_author_name: str    
    gh_author_email: str

    debug: bool

    # api server config
    host: str = "0.0.0.0"
    port: int = 8000

    # Agent config
    max_model_calls: int = 50

    @field_validator("github_app_private_key_path")
    @classmethod
    def _resolve_relative_to_env_file(cls, path: Path) -> Path:
        return path if path.is_absolute() else ENV_FILE.parent / path
