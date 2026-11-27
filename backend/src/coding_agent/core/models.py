from enum import StrEnum

from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    instruction: str
    repo: str = Field(
        pattern=r"^[\w.-]+/[\w.-]+$", description="GitHub repo as owner/name"
    )
    base_branch: str = "main"


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
