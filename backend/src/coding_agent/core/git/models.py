from typing import Annotated

from pydantic import (
    BaseModel,
    Field,
)

RepoName = Annotated[
    str, Field(pattern=r"^[\w.-]+/[\w.-]+$", description="GitHub repo as owner/name")
]


class Repository(BaseModel):
    full_name: str
    default_branch: str
