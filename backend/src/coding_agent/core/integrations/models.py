from pydantic import (
    BaseModel,
    Field,
)

from .base import IntegrationStatus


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
