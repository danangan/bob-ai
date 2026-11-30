from pathlib import Path
from urllib.parse import quote

from pydantic import PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE)

    # LLM API
    llm_provider: str
    llm_api_key: SecretStr
    llm_base_url: str
    llm_model: str
    # Must not exceed the context size the LLM server runs with
    llm_context_window: PositiveInt = 32_768

    # Github
    gh_app_client_id: str
    gh_app_private_key_path: Path
    gh_author_name: str
    gh_author_email: str

    debug: bool

    # api server config
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origin_regex: str = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"

    # Agent config
    max_model_calls: int = 50

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_username: str
    postgres_password: SecretStr
    postgres_db: str

    queue_name: str = "task"

    @property
    def database_url(self) -> str:
        user = quote(self.postgres_username, safe="")
        password = quote(self.postgres_password.get_secret_value(), safe="")
        return f"postgresql://{user}:{password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @field_validator("gh_app_private_key_path")
    @classmethod
    def _resolve_relative_to_env_file(cls, path: Path) -> Path:
        return path if path.is_absolute() else ENV_FILE.parent / path
