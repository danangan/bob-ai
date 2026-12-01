import pytest

from coding_agent.core.integrations.base import IntegrationError
from coding_agent.core.integrations.gitlab import GitLabIntegration

PROJECT = "/api/v4/projects/group%2Fsub%2Fapp"
ARGS = {"project": "group/sub/app"}


@pytest.fixture
def call(api_server, create_caller):
    url = f"{api_server.url}/"
    return create_caller(GitLabIntegration(), base_url=url, token="my-hidden-token\n")


def test_list_issues(api_server, call):
    issue = {"iid": 1, "title": "Bug", "author": {"username": "ann"}, "other": 1}
    link = '<https://elsewhere.example/?page=3>; rel="next"'
    api_server.add("GET", f"{PROJECT}/issues", [issue], Link=link)
    assert call("list_issues", **ARGS, search="log in", page=2) == {
        "issues": [{"iid": 1, "title": "Bug", "author": "ann"}],
        "next_page": 3,
    }
    [(_, path, _)] = api_server.requests
    assert "state=opened" in path and "search=log+in" in path and "page=2" in path
    assert api_server.headers["PRIVATE-TOKEN"] == "my-hidden-token"


def test_get_issue_without_system_notes(api_server, call):
    api_server.add("GET", f"{PROJECT}/issues/1", {"iid": 1, "description": "It broke"})
    notes = [{"body": "Why?", "author": {"username": "bo"}}]
    notes.append({"body": "closed", "system": True})
    api_server.add("GET", f"{PROJECT}/issues/1/notes", notes)
    assert call("get_issue", **ARGS, issue=1) == {
        "iid": 1,
        "description": "It broke",
        "comments": [{"body": "Why?", "author": "bo"}],
    }


def test_merge_requests(api_server, call):
    path = f"{PROJECT}/merge_requests"
    found = {"iid": 2, "title": "Fix", "draft": False}
    api_server.add("GET", path, [found])
    assert call("list_merge_requests", **ARGS, state="all") == {
        "merge_requests": [found]
    }
    assert "state=" not in api_server.requests[0][1]

    threads = [{"notes": [{"body": "Nice"}]}, {"notes": [{"body": "", "system": True}]}]
    api_server.add("GET", f"{path}/2", found)
    api_server.add("GET", f"{path}/2/discussions", threads)
    result = call("get_merge_request", **ARGS, merge_request=2)
    assert result["threads"] == [[{"body": "Nice"}]]

    file = {"new_path": "a.py", "diff": "+1", "collapsed": False}
    api_server.add("GET", f"{path}/2/diffs", [file | {"a_mode": "1"}])
    assert call("get_changes", **ARGS, merge_request=2) == {"files": [file]}


def test_changes(api_server, call):
    issues, merge_request = f"{PROJECT}/issues", f"{PROJECT}/merge_requests/2"
    api_server.add("POST", issues, {"iid": 3, "web_url": "u"}, 201)
    api_server.add("POST", f"{issues}/3/notes", {}, 201)
    api_server.add("POST", f"{merge_request}/discussions", {}, 201)
    created = call("create_issue", **ARGS, title="New", description="See `/tmp`")
    assert created == {"iid": 3, "web_url": "u"}
    call("comment_on_issue", **ARGS, issue=3, comment="Done")
    call("comment_on_mr", **ARGS, merge_request=2, comment="Looks good")
    assert api_server.requests == [
        ("POST", issues, {"title": "New", "description": "See `/tmp`"}),
        ("POST", f"{issues}/3/notes", {"body": "Done"}),
        ("POST", f"{merge_request}/discussions", {"body": "Looks good"}),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "/merge",
        "Nice\n/approve",
        "Nice\r\n  /close",
        "Nice\r\t/MERGE",
        "Nice /merge",
        "Nice\n /merge",
        "```\n/merge\n```",
    ],
)
def test_quick_actions_are_never_sent(api_server, call, text):
    for name, args in (
        ("comment_on_mr", {"merge_request": 2, "comment": text}),
        ("comment_on_issue", {"issue": 2, "comment": text}),
        ("create_issue", {"title": "New", "description": text}),
    ):
        with pytest.raises(IntegrationError, match="quick actions"):
            call(name, **ARGS, **args)
    assert api_server.requests == []


@pytest.mark.parametrize(
    "project", ["", "..", "../users", "a/../b?", "a?b=c", "a#b", "a%2Fb", "/a", "a\nb"]
)
def test_unsafe_projects_are_never_sent(api_server, call, project):
    with pytest.raises(IntegrationError, match="isn't a project's path"):
        call("list_issues", project=project)
    assert api_server.requests == []


def test_errors(api_server, call):
    message = {"message": {"title": ["is too long"]}}
    api_server.add("POST", f"{PROJECT}/issues", message, 400)
    with pytest.raises(IntegrationError, match=r"\(400\): title: \['is too long'\]"):
        call("create_issue", **ARGS, title="New")
    api_server.add("GET", f"{PROJECT}/issues", {"error": "invalid_token"}, 401)
    with pytest.raises(IntegrationError, match="invalid_token. check the token") as e:
        call("list_issues", **ARGS)
    assert "my-hidden-token" not in str(e.value)
