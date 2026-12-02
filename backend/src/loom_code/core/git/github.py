import base64
import time
from collections.abc import Callable, Iterator
from typing import Any
from urllib.parse import urlsplit

import jwt
import requests

from ..settings.models import GitHubConfig
from ..settings.store import NotConfiguredError
from .models import Repository

BASE_URL = "https://api.github.com"


class GitHubUnavailableError(Exception):
    pass


class ForeignURLError(ValueError):
    pass


def check_api_url(url: str) -> str:
    """The model chooses the URL, so this keeps the token from being sent anywhere
    but the API, e.g. by a prompt injection."""
    parts, base = urlsplit(url), urlsplit(BASE_URL)
    if (parts.scheme, parts.netloc) != (base.scheme, base.netloc) or parts.username:
        raise ForeignURLError(f"Only {BASE_URL} URLs are allowed, not {url}")
    return url


class GitHubHelper:
    """Implements GitHelperProtocol with a GitHub App installation token or a personal
    access token."""

    def __init__(
        self,
        get_config: Callable[[], GitHubConfig],
        author_name: str,
        author_email: str,
    ):
        self._get_config = get_config
        self._author_args = [
            "-c",
            f"user.name={author_name}",
            "-c",
            f"user.email={author_email}",
        ]
        # (client id, repo) -> installation id
        self._installation_ids: dict[tuple[str | None, str], int] = {}

    def _create_jwt(self):
        config = self._get_config()
        assert config.app_private_key is not None
        payload = {
            # Issued at time
            "iat": int(time.time()),
            # JWT expiration time (10 minutes maximum)
            "exp": int(time.time()) + 600,
            # GitHub App's client ID
            "iss": config.app_client_id,
        }

        return jwt.encode(
            payload, key=config.app_private_key.get_secret_value(), algorithm="RS256"
        )

    def _send(
        self, method: str, url: str, token: str, json_payload: dict | None = None
    ) -> requests.Response:
        resp = requests.request(
            method=method,
            url=url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2026-03-10",
            },
            json=json_payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp

    def _requests(self, method, url, json_payload=None):
        return self._send(method, url, self._create_jwt(), json_payload).json()

    def _get_pages(self, url: str, token: str) -> Iterator[Any]:
        next_url: str | None = f"{url}?per_page=100"
        while next_url:
            resp = self._send("GET", next_url, token)
            yield resp.json()
            next_url = resp.links.get("next", {}).get("url")

    def _create_installation_token(self, installation_id: int) -> str:
        return self._requests(
            "POST", f"{BASE_URL}/app/installations/{installation_id}/access_tokens"
        )["token"]

    def _list_app_repositories(self) -> list[Repository]:
        """Lists the repos the agent can push to, across all installations of the app."""
        return [
            Repository.model_validate(repo)
            for installations in self._get_pages(
                f"{BASE_URL}/app/installations", self._create_jwt()
            )
            for installation in installations
            if not installation["suspended_at"]
            for page in self._get_pages(
                f"{BASE_URL}/installation/repositories",
                self._create_installation_token(installation["id"]),
            )
            for repo in page["repositories"]
            if not (repo["archived"] or repo["disabled"])
        ]

    def _list_token_repositories(self, token: str) -> list[Repository]:
        """Lists the repos the token's user can access, including organization repos."""
        return [
            Repository.model_validate(repo)
            for page in self._get_pages(f"{BASE_URL}/user/repos", token)
            for repo in page
            if not (repo["archived"] or repo["disabled"])
        ]

    def list_repositories(self) -> list[Repository]:
        try:
            config = self._get_config()
            if config.auth_type == "token":
                assert config.api_token is not None
                repos = self._list_token_repositories(
                    config.api_token.get_secret_value()
                )
            else:
                repos = self._list_app_repositories()
        except requests.RequestException as e:
            raise GitHubUnavailableError(str(e)) from e
        except NotConfiguredError as e:
            raise GitHubUnavailableError(str(e)) from e
        return sorted(repos, key=lambda repo: repo.full_name.lower())

    def _token(self, config: GitHubConfig, repo: str) -> str:
        if config.auth_type == "token":
            assert config.api_token is not None
            return config.api_token.get_secret_value()
        # Works for both user and org owned repos
        key = (config.app_client_id, repo)
        if key not in self._installation_ids:
            installation = self._requests(
                "GET", f"{BASE_URL}/repos/{repo}/installation"
            )
            self._installation_ids[key] = installation["id"]

        return self._create_installation_token(self._installation_ids[key])

    # This is the token used for git cli operation
    def get_access_token(self, repo: str) -> str:
        return self._token(self._get_config(), repo)

    def auth_command(self, repo: str, args: list[str]) -> list[str]:
        token = self.get_access_token(repo)
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        return [
            args[0],
            "-c",
            f"http.https://github.com/.extraheader=AUTHORIZATION: basic {basic}",
            *self._author_args,
            *args[1:],
        ]

    def request(self, repo: str, method: str, url: str, payload: dict | None) -> dict:
        resp = requests.request(
            method,
            check_api_url(url),
            headers={
                "Authorization": f"Bearer {self.get_access_token(repo)}",
                "Accept": "application/vnd.github+json",
            },
            json=payload,
            timeout=30,
            allow_redirects=False,
        )
        resp.raise_for_status()
        return resp.json()

    def default_branch(self, repo: str) -> str:
        return self.request(repo, "GET", f"{BASE_URL}/repos/{repo}", None)[
            "default_branch"
        ]
