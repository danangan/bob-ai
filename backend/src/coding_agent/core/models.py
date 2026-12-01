from enum import StrEnum
from typing import Annotated

import jwt
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)

from .integrations.base import IntegrationStatus
from .schedule import check_cron, check_timezone

CronSchedule = Annotated[str, AfterValidator(check_cron)]
Timezone = Annotated[str, AfterValidator(check_timezone)]

RepoName = Annotated[
    str, Field(pattern=r"^[\w.-]+/[\w.-]+$", description="GitHub repo as owner/name")
]


class TaskRequest(BaseModel):
    title: (
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
        ]
        | None
    ) = Field(default=None, description="Only for the user. The agent doesn't get it.")
    instruction: str
    repo: RepoName | None = Field(
        default=None, description="Only optional with a system prompt"
    )
    base_branch: str = "main"
    system_prompt: (
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000),
        ]
        | None
    ) = Field(
        default=None,
        description="Replaces the default, which is to open a pull request",
    )
    model: str | None = Field(
        default=None,
        min_length=1,
        description="Defaults to the served model matching LLM_MODEL",
    )
    schedule: CronSchedule | None = Field(
        default=None,
        description="Cron schedule, at most hourly. Runs once, right away, if omitted",
    )
    timezone: Timezone = Field(
        default="UTC", description="IANA time zone of the schedule"
    )

    @model_validator(mode="after")
    def _check_repo(self):
        if self.repo is None and self.system_prompt is None:
            raise ValueError("Choose a repository, or enter a system prompt")
        return self


class ChatMessageRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatRequest(ChatMessageRequest):
    repo: RepoName | None = None
    base_branch: str = "main"
    model: str | None = Field(
        default=None,
        min_length=1,
        description="Defaults to the served model matching LLM_MODEL",
    )


class ModelList(BaseModel):
    default: str
    models: list[str]
    error: str | None = None


class Repository(BaseModel):
    full_name: str
    default_branch: str


class RunStatus(StrEnum):
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"


class TaskStatus(StrEnum):
    """The latest run's status, unless the task is waiting for a run or was cancelled
    before its first one."""

    SCHEDULED = "scheduled"
    """Waiting for its first scheduled run."""
    PENDING = "pending"
    """In the queue, including for a retry."""
    RUNNING = RunStatus.RUNNING
    SUCCESS = RunStatus.SUCCESS
    FAILED = RunStatus.FAILED
    CANCELLING = RunStatus.CANCELLING
    CANCELLED = RunStatus.CANCELLED


class ReplyStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


def _check_private_key(key: SecretStr) -> SecretStr:
    try:
        jwt.encode({}, key.get_secret_value(), algorithm="RS256")
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError) as e:
        raise ValueError("not a valid RSA private key in PEM format") from e
    return key


ApiKey = Annotated[SecretStr, Field(min_length=1)]
PrivateKey = Annotated[SecretStr, AfterValidator(_check_private_key)]


class LLMConfigPublic(BaseModel):
    """An OpenAI-compatible server."""

    api_url: Annotated[
        str, StringConstraints(strip_whitespace=True, pattern=r"^https?://\S+$")
    ]


class LLMConfigUpdate(LLMConfigPublic):
    api_key: ApiKey | None = Field(
        default=None, description="Required when the URL changes"
    )


class LLMConfig(LLMConfigPublic):
    api_key: ApiKey


class GitHubConfigPublic(BaseModel):
    app_client_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1)
    ]


class GitHubConfigUpdate(GitHubConfigPublic):
    app_private_key: PrivateKey | None = Field(
        default=None, description="Keeps the saved key if omitted"
    )


class GitHubConfig(GitHubConfigPublic):
    app_private_key: PrivateKey


class SandboxConfig(BaseModel):
    enabled: bool = Field(
        description="Runs tasks in a Lima VM. Otherwise, they run directly on this computer."
    )


class UserConfigPublic(BaseModel):
    llm: LLMConfigPublic | None
    github: GitHubConfigPublic | None
    sandbox: SandboxConfig


class UserConfig(BaseModel):
    llm: LLMConfig | None = None
    github: GitHubConfig | None = None
    sandbox: SandboxConfig = SandboxConfig(enabled=True)


class VariableUpdate(BaseModel):
    # Hidden when logged, even if it isn't a secret
    value: Annotated[SecretStr, Field(min_length=1, max_length=20_000)]
    secret: bool


class VariablePublic(BaseModel):
    name: str
    value: str | None = Field(description="null for a secret")
    secret: bool
    updated_at: str


class IntegrationVariablePublic(BaseModel):
    name: str
    description: str
    secret: bool
    problem: str | None = Field(
        description="Why the integration can't use it, if it can't"
    )


class IntegrationToolPublic(BaseModel):
    name: str
    description: str


class IntegrationPublic(BaseModel):
    id: str
    name: str
    description: str = Field(description="Markdown")
    status: IntegrationStatus
    variables: list[IntegrationVariablePublic]
    tools: list[IntegrationToolPublic]


class IntegrationUpdate(BaseModel):
    status: IntegrationStatus
