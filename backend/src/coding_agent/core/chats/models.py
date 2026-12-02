from enum import StrEnum
from typing import Annotated

from pydantic import (
    BaseModel,
    Field,
    StringConstraints,
)

from ..git.models import RepoName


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


class ReplyStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"
