from anthropic import Anthropic, AnthropicError
from openai import OpenAI, OpenAIError

TIMEOUT_SECONDS = 10


class LLMUnavailableError(Exception):
    pass


def resolve_default_model(configured: str, models: list[str]) -> str:
    """Finds the served model for LLM_MODEL, which may omit a suffix such as `:Q4_K_M`."""
    if configured in models or not models:
        return configured
    return next((m for m in models if configured.lower() in m.lower()), models[0])


class LLMClient:
    """Lists upstream models with the SDKs LangChain uses, so LLM_BASE_URL resolves the same way."""

    def __init__(self, provider: str, base_url: str, api_key: str):
        client = Anthropic if provider == "anthropic" else OpenAI
        self._client = client(
            base_url=base_url.strip(),
            api_key=api_key,
            timeout=TIMEOUT_SECONDS,
            max_retries=0,
        )

    def list_models(self) -> list[str]:
        try:
            return [model.id for model in self._client.models.list()]
        except (AnthropicError, OpenAIError) as e:
            raise LLMUnavailableError(str(e)) from e
        except (AttributeError, ValueError) as e:
            # The SDKs don't wrap errors from bodies that aren't a JSON model list
            raise LLMUnavailableError(
                "unexpected response from the LLM server, check LLM_BASE_URL"
            ) from e

    def close(self):
        self._client.close()
