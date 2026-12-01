from collections.abc import Callable
from typing import Annotated

from pydantic import BaseModel, Field


class BulkDeleteRequest(BaseModel):
    ids: Annotated[list[str], Field(min_length=1, max_length=100)]


class BulkDeleteResult(BaseModel):
    kept: list[str] = Field(description="The ones that are running")


def bulk_delete(
    ids: list[str], delete: Callable[[str], bool], exists: Callable[[str], bool]
) -> BulkDeleteResult:
    """Deletes each one separately, so that ones that are running don't affect the
    others. Ignores ones that don't exist."""
    unique = dict.fromkeys(ids)
    return BulkDeleteResult(kept=[id for id in unique if not delete(id) and exists(id)])
