from typing import Annotated

from pydantic import (
    BaseModel,
    Field,
    SecretStr,
)

VariableName = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_]*$", max_length=100)]


class VariableUpdate(BaseModel):
    # Hidden when logged, even if it isn't a secret
    value: Annotated[SecretStr, Field(min_length=1, max_length=20_000)]
    secret: bool


class VariablePublic(BaseModel):
    name: str
    value: str | None = Field(description="null for a secret")
    secret: bool
    updated_at: str
