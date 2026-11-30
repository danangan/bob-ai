import base64
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import jwt
import requests

from ..models import Repository

BASE_URL = "https://api.github.com"


class GitHubUnavailableError(Exception):
    pass


class GitHubHelper:
    """Implements GitHelperProtocol with GitHub App installation tokens."""

    def __init__(
        self, gh_app_client_id: str, key_path: Path, author_name: str, author_email: str
    ):
        self._key_path = key_path
        self._gh_app_client_id = gh_app_client_id
        self._author_args = [
            "-c",
            f"user.name={author_name}",
            "-c",
            f"user.email={author_email}",
        ]
        # repo -> installation id
        self._installation_ids: dict[str, int] = {}

    def _create_jwt(self):
        with open(self._key_path, "rb") as pem_file:
            signing_key = pem_file.read()

        payload = {
            # Issued at time
            "iat": int(time.time()),
            # JWT expiration time (10 minutes maximum)
            "exp": int(time.time()) + 600,
            # GitHub App's client ID
            "iss": self._gh_app_client_id,
        }

        return jwt.encode(payload, key=signing_key, algorithm="RS256")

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

    def list_repositories(self) -> list[Repository]:
        """Lists the repos the agent can push to, across all installations of the app."""
        try:
            repos = [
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
        except requests.RequestException as e:
            raise GitHubUnavailableError(str(e)) from e
        except (OSError, jwt.PyJWTError) as e:
            raise GitHubUnavailableError(
                "could not sign in as the GitHub App, check GH_APP_PRIVATE_KEY_PATH"
            ) from e
        return sorted(repos, key=lambda repo: repo.full_name.lower())

    # This is the token used for git cli operation
    def get_installation_access_token(self, repo: str) -> str:
        # Works for both user and org owned repos
        if repo not in self._installation_ids:
            installation = self._requests(
                "GET", f"{BASE_URL}/repos/{repo}/installation"
            )
            self._installation_ids[repo] = installation["id"]

        return self._create_installation_token(self._installation_ids[repo])

    def auth_command(self, repo: str, args: list[str]) -> list[str]:
        token = self.get_installation_access_token(repo)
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
            url,
            headers={
                "Authorization": f"Bearer {self.get_installation_access_token(repo)}",
                "Accept": "application/vnd.github+json",
            },
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
