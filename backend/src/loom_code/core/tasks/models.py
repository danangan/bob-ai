from enum import StrEnum
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    StringConstraints,
    model_validator,
)

from ..git.models import RepoName
from .schedule import check_cron, check_timezone

CronSchedule = Annotated[str, AfterValidator(check_cron)]


Timezone = Annotated[str, AfterValidator(check_timezone)]


DEFAULT_TIMEOUT_MINUTES = 15
MAX_TIMEOUT_MINUTES = 12 * 60


class TaskRequest(BaseModel):
    title: (
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
        ]
        | None
    ) = Field(default=None, description="Only for the user. The agent doesn't get it.")
    instruction: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    repo: RepoName | None = Field(
        default=None, description="Only optional with a system prompt"
    )
    repos: list[RepoName] = Field(
        default_factory=list, description="The repositories to work on"
    )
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
        description="Defaults to the first model the LLM server lists",
    )
    timeout_minutes: int = Field(
        default=DEFAULT_TIMEOUT_MINUTES,
        ge=1,
        le=MAX_TIMEOUT_MINUTES,
        description="A run that takes longer is stopped and fails",
    )
    schedule: CronSchedule | None = Field(
        default=None,
        description="Cron schedule, at most hourly. Runs once, right away, if omitted",
    )
    timezone: Timezone = Field(
        default="UTC", description="IANA time zone of the schedule"
    )

    @model_validator(mode="after")
    def _sync_repos(self):
        if self.repos:
            self.repo = self.repos[0]
        elif self.repo:
            self.repos = [self.repo]
        return self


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
