import os
from pathlib import Path

from coding_agent.core.config import Config

EVALS_DIR = Path(__file__).parent
DATASET_PATH = EVALS_DIR / ".dataset.json"
FIXTURES_DIR = EVALS_DIR / "repo_fixtures"

JUDGE_MODEL = os.environ.get("EVAL_JUDGE_MODEL", "claude-sonnet-5-5")


def judge_api_key() -> str:
    """The agent's own key; the judge uses Anthropic like the agent does."""
    return Config().llm_api_key.get_secret_value()


def judge_env() -> dict[str, str]:
    """Env vars that point the `deepeval` CLI at the judge model."""
    return {
        "USE_ANTHROPIC_MODEL": "1",
        "ANTHROPIC_MODEL_NAME": JUDGE_MODEL,
        "ANTHROPIC_API_KEY": judge_api_key(),
    }
