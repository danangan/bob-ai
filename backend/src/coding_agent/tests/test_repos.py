import json

import jwt
import pytest
import requests

from coding_agent.core.git.github import (
    BASE_URL,
    GitHubHelper,
    GitHubUnavailableError,
)
from coding_agent.core.models import GitHubConfig

INSTALLATIONS = f"{BASE_URL}/app/installations"
REPOSITORIES = f"{BASE_URL}/installation/repositories"


def repo(name: str, branch: str = "main", **flags) -> dict:
    return {
        "full_name": name,
        "default_branch": branch,
        "archived": False,
        "disabled": False,
    } | flags


def response(body, next_url: str | None = None, status: int = 200):
    resp = requests.Response()
    resp.status_code = status
    resp._content = json.dumps(body).encode()
    if next_url:
        resp.headers["Link"] = f'<{next_url}>; rel="next"'
    return resp


@pytest.fixture
def github(monkeypatch, user_config_store):
    monkeypatch.setattr(GitHubHelper, "_create_jwt", lambda self: "jwt")
    return GitHubHelper(user_config_store.get_github, "name", "email")


def test_lists_repos_across_pages_and_installations(github, monkeypatch):
    responses = {
        ("GET", f"{INSTALLATIONS}?per_page=100", "jwt"): response(
            [{"id": 1, "suspended_at": None}, {"id": 2, "suspended_at": "2026-01-01"}],
            next_url=f"{INSTALLATIONS}?page=2",
        ),
        ("GET", f"{INSTALLATIONS}?page=2", "jwt"): response(
            [{"id": 3, "suspended_at": None}]
        ),
        ("POST", f"{INSTALLATIONS}/1/access_tokens", "jwt"): response({"token": "t1"}),
        ("POST", f"{INSTALLATIONS}/3/access_tokens", "jwt"): response({"token": "t3"}),
        ("GET", f"{REPOSITORIES}?per_page=100", "t1"): response(
            {"repositories": [repo("org/zeta"), repo("org/old", archived=True)]},
            next_url=f"{REPOSITORIES}?page=2",
        ),
        ("GET", f"{REPOSITORIES}?page=2", "t1"): response(
            {"repositories": [repo("org/Beta", "master")]}
        ),
        ("GET", f"{REPOSITORIES}?per_page=100", "t3"): response(
            {"repositories": [repo("me/app"), repo("me/off", disabled=True)]}
        ),
    }

    def fake_request(method, url, headers, **kwargs):
        token = headers["Authorization"].removeprefix("Bearer ")
        return responses.pop((method, url, token))

    monkeypatch.setattr(requests, "request", fake_request)

    repos = [(r.full_name, r.default_branch) for r in github.list_repositories()]
    assert repos == [("me/app", "main"), ("org/Beta", "master"), ("org/zeta", "main")]
    assert not responses


def test_wraps_github_errors(github, monkeypatch):
    monkeypatch.setattr(
        requests, "request", lambda *args, **kwargs: response({}, status=401)
    )
    with pytest.raises(GitHubUnavailableError, match="401"):
        github.list_repositories()


def test_reports_missing_settings(user_config_store):
    github = GitHubHelper(user_config_store.get_github, "name", "email")
    with pytest.raises(GitHubUnavailableError, match="Settings"):
        github.list_repositories()


def test_uses_new_settings_without_a_restart(
    monkeypatch, user_config_store, private_key, public_key
):
    issuers = []

    def fake_request(method, url, headers, **kwargs):
        token = headers["Authorization"].removeprefix("Bearer ")
        if url.endswith("/installation"):
            claims = jwt.decode(token, public_key, algorithms=["RS256"])
            issuers.append(claims["iss"])
            return response({"id": len(issuers)})
        return response({"token": url})

    monkeypatch.setattr(requests, "request", fake_request)
    github = GitHubHelper(user_config_store.get_github, "name", "email")

    tokens = []
    for client_id in ("app-1", "app-1", "app-2"):
        user_config_store.save_github(
            GitHubConfig(app_client_id=client_id, app_private_key=private_key)
        )
        tokens.append(github.get_installation_access_token("owner/repo"))

    # Installation ids are cached, but not across apps
    assert issuers == ["app-1", "app-2"]
    assert [t.split("/")[-2] for t in tokens] == ["1", "1", "2"]


def test_repos_endpoint(client):
    response = client.get("/repos")
    assert response.status_code == 200
    assert response.json() == [{"full_name": "owner/repo", "default_branch": "master"}]


def test_repos_endpoint_reports_github_failure(client, repository_lister):
    repository_lister.error = "401 Unauthorized"
    response = client.get("/repos")
    assert response.status_code == 502
    assert response.json()["detail"] == "Could not list repositories: 401 Unauthorized"
