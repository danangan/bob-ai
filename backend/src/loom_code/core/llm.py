from collections.abc import Callable

from openai import OpenAI, OpenAIError

from .settings.models import LLMConfig
from .settings.store import NotConfiguredError

TIMEOUT_SECONDS = 10


class LLMUnavailableError(Exception):
    pass


class LLMNotConfiguredError(LLMUnavailableError):
    pass


def resolve_default_model(configured: str, models: list[str]) -> str:
    """Finds the served model for LLM_MODEL, which may omit a suffix such as `:Q4_K_M`."""
    if configured in models or not models:
        return configured
    return next((m for m in models if configured.lower() in m.lower()), models[0])


class LLMClient:
    """Lists upstream models with the SDK LangChain uses, so the API URL resolves the same way."""

    def __init__(self, get_config: Callable[[], LLMConfig]):
        self._get_config = get_config

    def _create_client(self) -> OpenAI:
        config = self._get_config()
        return OpenAI(
            base_url=config.api_url,
            api_key=config.api_key.get_secret_value(),
            timeout=TIMEOUT_SECONDS,
            max_retries=0,
        )

    def list_models(self) -> list[str]:
        try:
            with self._create_client() as client:
                return [model.id for model in client.models.list()]
        except NotConfiguredError as e:
            raise LLMNotConfiguredError(str(e)) from e
        except OpenAIError as e:
            raise LLMUnavailableError(str(e)) from e
        except (AttributeError, ValueError) as e:
            # The SDK doesn't wrap errors from bodies that aren't a JSON model list
            raise LLMUnavailableError(
                "unexpected response from the LLM server, check the API URL in Settings"
            ) from e
