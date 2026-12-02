from typing import Annotated, Literal

import jwt
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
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


def _strip_api_token(token: SecretStr) -> SecretStr:
    value = token.get_secret_value().strip()
    if not value:
        raise ValueError("must not be empty")
    return SecretStr(value)


ApiToken = Annotated[SecretStr, AfterValidator(_strip_api_token)]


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
    auth_type: Literal["app", "token"] = Field(
        default="app", description="A GitHub App or a personal access token"
    )
    app_client_id: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None
    ) = None


class GitHubConfigUpdate(GitHubConfigPublic):
    app_private_key: PrivateKey | None = Field(
        default=None, description="Keeps the saved key if omitted"
    )
    api_token: ApiToken | None = Field(
        default=None, description="Keeps the saved token if omitted"
    )


class GitHubConfig(GitHubConfigPublic):
    app_private_key: PrivateKey | None = None
    api_token: ApiToken | None = None

    @model_validator(mode="after")
    def _check_credentials(self) -> GitHubConfig:
        if self.auth_type == "app":
            if self.app_client_id is None:
                raise ValueError("The Client ID is required for a GitHub App")
            if self.app_private_key is None:
                raise ValueError("The private key is required for a GitHub App")
        elif self.api_token is None:
            raise ValueError("The API token is required")
        return self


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
