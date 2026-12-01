from collections.abc import Callable

from fastapi import HTTPException, status


def check_changed(changed: bool, exists: Callable[[], bool], conflict: str):
    """Raises an error if a task or chat wasn't changed. `conflict` is why it couldn't
    be, if it exists."""
    if changed:
        return
    if not exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    raise HTTPException(status.HTTP_409_CONFLICT, conflict)
