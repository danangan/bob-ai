import os
from pathlib import Path

from pydantic import PositiveInt, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(
    os.environ.get("CODING_AGENT_ENV_FILE")
    or Path(__file__).resolve().parents[3] / ".env"
)


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # The LLM server and GitHub App are set in the app, see UserConfigStore
    llm_model: str
    # Must not exceed the context size the LLM server runs with
    llm_context_window: PositiveInt = 32_768

    gh_author_name: str
    gh_author_email: str

    debug: bool

    # api server config
    # Requests need the API token, but it isn't encrypted, so keep this on localhost
    host: str = "127.0.0.1"
    # Accepted Host headers
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]
    port: int = 8000
    cors_origin_regex: str = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"

    database_path: Path = Path.home() / ".coding-agent" / "data" / "coding-agent.db"

    @field_validator("database_path")
    @classmethod
    def _resolve_relative_to_env_file(cls, path: Path) -> Path:
        return path if path.is_absolute() else ENV_FILE.parent / path
