from enum import StrEnum

from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    instruction: str
    repo: str = Field(
        pattern=r"^[\w.-]+/[\w.-]+$", description="GitHub repo as owner/name"
    )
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


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
