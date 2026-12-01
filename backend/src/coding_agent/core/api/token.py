"""The API's password. Clients on this computer read it from a file that only the
current user can read. VMs, other users and websites can't."""

import hmac
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..security.private_file import create_private_file

# Must match ui/src-tauri/src/background.rs
TOKEN_PATH = Path.home() / ".coding-agent" / "api-token"
MIN_CHARS = 32


def load_or_create_token(path: Path = TOKEN_PATH) -> str:
    create_private_file(path, secrets.token_urlsafe(32).encode())
    path.chmod(0o600)
    token = path.read_text().strip()
    if len(token) < MIN_CHARS:
        raise ValueError(f"{path} is damaged. Delete it and restart the API.")
    return token


def create_token_check(token: str) -> Callable[..., None]:
    def check(
        credentials: Annotated[
            HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
        ],
    ):
        sent = credentials.credentials if credentials else ""
        # Takes the same time wherever they differ. Only accepts non-ASCII as bytes.
        if not hmac.compare_digest(sent.encode(), token.encode()):
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "Missing or wrong API token",
                headers={"WWW-Authenticate": "Bearer"},
            )

    return check
