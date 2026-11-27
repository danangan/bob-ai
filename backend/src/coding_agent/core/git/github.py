import base64
import time
from pathlib import Path

import jwt
import requests

BASE_URL = "https://api.github.com"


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

    def _requests(self, method, url, json_payload=None):
        resp = requests.request(
            method=method,
            url=url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self._create_jwt()}",
                "X-GitHub-Api-Version": "2026-03-10",
            },
            json=json_payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    # This is the token used for git cli operation
    def get_installation_access_token(self, repo: str) -> str:
        # Works for both user and org owned repos
        if repo not in self._installation_ids:
            installation = self._requests(
                "GET", f"{BASE_URL}/repos/{repo}/installation"
            )
            self._installation_ids[repo] = installation["id"]

        url = (
            f"{BASE_URL}/app/installations/{self._installation_ids[repo]}/access_tokens"
        )
        return self._requests("POST", url)["token"]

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
