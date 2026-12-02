from typing import Annotated, Literal

import jwt
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    SecretStr,
    StringConstraints,
)


class ModelList(BaseModel):
    """`default` is None when the LLM server can't be used, and `problem` says why."""

    default: str | None
    models: list[str]
    error: str | None = None
    problem: Literal["not_configured", "unreachable"] | None = None


def _check_private_key(key: SecretStr) -> SecretStr:
    try:
        jwt.encode({}, key.get_secret_value(), algorithm="RS256")
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError) as e:
        raise ValueError("not a valid RSA private key in PEM format") from e
    return key


ApiKey = Annotated[SecretStr, Field(min_length=1)]


PrivateKey = Annotated[SecretStr, AfterValidator(_check_private_key)]


class LLMConfigPublic(BaseModel):
    """An OpenAI-compatible server."""

    api_url: Annotated[
        str, StringConstraints(strip_whitespace=True, pattern=r"^https?://\S+$")
    ]


class LLMConfigUpdate(LLMConfigPublic):
    api_key: ApiKey | None = Field(
        default=None, description="Required when the URL changes"
    )


class LLMConfig(LLMConfigPublic):
    api_key: ApiKey


class GitHubConfigPublic(BaseModel):
    app_client_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1)
    ]


class GitHubConfigUpdate(GitHubConfigPublic):
    app_private_key: PrivateKey | None = Field(
        default=None, description="Keeps the saved key if omitted"
    )


class GitHubConfig(GitHubConfigPublic):
    app_private_key: PrivateKey


class SandboxConfigPublic(BaseModel):
    enabled: bool = Field(
        description="Runs tasks in a VM. Otherwise, they run directly on this computer."
    )


class SandboxConfig(SandboxConfigPublic):
    kernel: str | None = Field(
        default=None, description="Path to a Linux kernel for the native macOS sandbox"
    )
    initrd: str | None = Field(
        default=None, description="Optional initrd for the native macOS sandbox"
    )
    rootfs: str | None = Field(
        default=None,
        description="Path to a Linux root filesystem image for the native sandbox",
    )


class UserConfigPublic(BaseModel):
    llm: LLMConfigPublic | None
    github: GitHubConfigPublic | None
    sandbox: SandboxConfigPublic


class UserConfig(BaseModel):
    llm: LLMConfig | None = None
    github: GitHubConfig | None = None
    sandbox: SandboxConfig = SandboxConfig(enabled=True)
