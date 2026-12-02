from typing import Annotated

from pydantic import (
    BaseModel,
    Field,
)

from .base import IntegrationCategory, IntegrationStatus

# With the longest tool name, it has to fit in the 64 characters that LLMs allow
MAX_NAME_LENGTH = 30


class InstanceSettings(BaseModel):
    name: Annotated[
        str,
        Field(
            description="Part of its tools' names",
            pattern=r"^[A-Za-z0-9][A-Za-z0-9 _-]*$",
            max_length=MAX_NAME_LENGTH,
            examples=["Web shop"],
        ),
    ]
    status: IntegrationStatus = IntegrationStatus.ENABLED
    secrets: Annotated[
        dict[str, str],
        Field(
            description="The name of the secret each secret field uses",
            examples=[{"api_token": "WORK_JIRA_TOKEN"}],
        ),
    ] = {}
    static: Annotated[
        dict[str, str],
        Field(
            description="Non-sensitive values stored directly on the instance",
            examples=[{"site_url": "https://example.atlassian.net"}],
        ),
    ] = {}


class InstancePublic(InstanceSettings):
    id: str
    tool_prefix: str = Field(description="What its tools' names start with")
    problems: list[str] = Field(description="Why it can't be used, if it can't")


class InstanceCreated(BaseModel):
    id: str


class IntegrationFieldPublic(BaseModel):
    key: str
    label: str
    description: str
    secret: bool
    required: bool
    default: str | None


class IntegrationToolPublic(BaseModel):
    name: str
    description: str
    makes_changes: bool


class IntegrationPublic(BaseModel):
    id: str
    name: str
    category: IntegrationCategory
    summary: str
    description: str = Field(description="Markdown")
    fields: list[IntegrationFieldPublic]
    tools: list[IntegrationToolPublic]
    instances: list[InstancePublic]
