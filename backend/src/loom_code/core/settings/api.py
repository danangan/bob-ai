from typing import Protocol

from fastapi import APIRouter, HTTPException, status

from .models import (
    GitHubConfig,
    GitHubConfigUpdate,
    LLMConfig,
    LLMConfigUpdate,
    SandboxConfig,
    SandboxConfigPublic,
    UserConfig,
    UserConfigPublic,
)


class UserConfigStoreProtocol(Protocol):
    def get(self) -> UserConfig: ...

    def save_llm(self, llm: LLMConfig) -> None: ...

    def save_github(self, github: GitHubConfig) -> None: ...

    def save_sandbox(self, sandbox: SandboxConfig) -> None: ...


def create_config_router(user_config_store: UserConfigStoreProtocol) -> APIRouter:
    router = APIRouter(prefix="/config")

    @router.get("", response_model=UserConfigPublic)
    def get_config() -> UserConfig:
        return user_config_store.get()

    @router.put("/llm", status_code=status.HTTP_204_NO_CONTENT)
    def update_llm_config(update: LLMConfigUpdate):
        if update.api_key is not None:
            user_config_store.save_llm(
                LLMConfig(api_url=update.api_url, api_key=update.api_key)
            )
            return
        # Reusing the key for a new URL would let anyone who can reach this API send
        # the key to their own server
        saved = user_config_store.get().llm
        if saved is None or saved.api_url != update.api_url:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Enter the API key, which is required for a new URL",
            )

    @router.put("/github", status_code=status.HTTP_204_NO_CONTENT)
    def update_github_config(update: GitHubConfigUpdate):
        saved = user_config_store.get().github
        if update.auth_type == "token":
            token = update.api_token
            if token is None and saved is not None and saved.auth_type == "token":
                token = saved.api_token
            if token is None:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "Enter the API token"
                )
            user_config_store.save_github(
                GitHubConfig(auth_type="token", api_token=token)
            )
            return

        private_key = update.app_private_key
        if private_key is None and saved is not None and saved.auth_type == "app":
            private_key = saved.app_private_key
        if private_key is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Enter the private key"
            )
        client_id = update.app_client_id
        if client_id is None and saved is not None and saved.auth_type == "app":
            client_id = saved.app_client_id
        if client_id is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Enter the Client ID"
            )
        user_config_store.save_github(
            GitHubConfig(
                auth_type="app",
                app_client_id=client_id,
                app_private_key=private_key,
            )
        )

    @router.put("/sandbox", status_code=status.HTTP_204_NO_CONTENT)
    def update_sandbox_config(update: SandboxConfigPublic):
        # Keeps the native sandbox's paths, which the API doesn't expose
        current = user_config_store.get().sandbox
        user_config_store.save_sandbox(current.model_copy(update=update.model_dump()))

    return router
