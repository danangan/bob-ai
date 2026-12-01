import stat
from concurrent.futures import ThreadPoolExecutor

import pytest

from coding_agent.core.api.token import load_or_create_token
from coding_agent.tests.conftest import API_TOKEN


def endpoints(client):
    return [
        (method, path)
        for path, methods in client.app.openapi()["paths"].items()
        for method in methods
    ]


@pytest.mark.parametrize(
    "authorization",
    [None, "", "Bearer", "Bearer ", "Bearer wrong", f"Basic {API_TOKEN}", API_TOKEN],
)
def test_everything_but_the_health_check_needs_the_token(client, authorization):
    del client.headers["Authorization"]
    headers = {} if authorization is None else {"Authorization": authorization}
    checked = endpoints(client)
    assert len(checked) > 15
    assert ("put", "/config/sandbox") in checked
    assert ("post", "/chats") in checked
    for method, path in checked:
        response = client.request(method, path, headers=headers)
        expected = 200 if path == "/healthz" else 401
        assert (path, response.status_code) == (path, expected)


def test_non_ascii_token_is_rejected(client):
    headers = {"Authorization": "Bearer tökén".encode()}
    assert client.get("/config", headers=headers).status_code == 401


def test_rejected_changes_are_not_made(client, user_config_store):
    headers = {"Authorization": "Bearer wrong"}
    response = client.put("/config/sandbox", json={"enabled": False}, headers=headers)
    assert response.status_code == 401
    assert user_config_store.get().sandbox.enabled

    assert client.put("/config/sandbox", json={"enabled": False}).status_code == 204
    assert not user_config_store.get().sandbox.enabled


def test_token_is_private_and_kept(tmp_path):
    path = tmp_path / "new-folder" / "api-token"
    with ThreadPoolExecutor(8) as pool:
        tokens = set(pool.map(lambda _: load_or_create_token(path), range(16)))
    assert len(tokens) == 1
    assert len(tokens.pop()) >= 40
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert [file.name for file in path.parent.iterdir()] == ["api-token"]

    path.chmod(0o644)
    load_or_create_token(path)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.parametrize("content", ["", "short"])
def test_damaged_token_is_not_accepted(tmp_path, content):
    path = tmp_path / "api-token"
    path.write_text(content)
    with pytest.raises(ValueError, match="damaged"):
        load_or_create_token(path)
