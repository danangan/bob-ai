from collections.abc import Mapping, Sequence
from typing import Annotated, Any, Literal
from urllib.parse import quote

from langchain.tools import BaseTool, tool
from pydantic import Field

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
    makes_changes,
)
from .http import ApiClient, check_path_value

PAGE_SIZE = 20
MAX_COMMENTS = 20
HINTS = {
    401: "check the token and the GitLab URL, and that the token hasn't expired",
    403: "the token isn't allowed to do this",
    404: "it doesn't exist, or the token can't access it",
}
ISSUE_FIELDS = ("iid", "title", "state", "web_url", "labels", "updated_at", "author")
MERGE_REQUEST_FIELDS = (*ISSUE_FIELDS, "draft", "source_branch", "target_branch")

DESCRIPTION = """\
Lets the agent read issues, merge requests and their changes, create issues, and add comments. \
It works with GitLab.com and your own GitLab server. It can't merge, approve or push.

1. In GitLab, open **Edit profile**, **Access**, **Personal access tokens**, and create a \
token. Choose **Fine-grained token** if your GitLab has it, and limit it to the projects the \
agent needs. [About fine-grained tokens](https://docs.gitlab.com/auth/tokens/fine_grained_access_tokens/)
2. In **Secrets and variables**, save the token as a secret. For your own server, also save its \
URL as a variable. You can choose their names.
3. Add an instance, and choose which of them it uses. Add another for each server or account.

**A fine-grained token** needs **Read** for **Work Item** and **Merge Request**. To make \
changes, it also needs **Create**. **A legacy token** needs `read_api`. For changes, it needs \
`api`, which can do much more than these tools.

The agent is told to only change GitLab when you or the task ask for it, but nothing enforces \
that. Issues, comments and changes can include instructions written by other people. Text \
from the agent can't have [quick actions](https://docs.gitlab.com/user/project/quick_actions/), \
such as `/merge`."""


def _get_details(body: Any) -> list[str]:
    found = []
    for key in ("message", "error", "error_description"):
        value = body.get(key)
        if isinstance(value, dict):
            value = "; ".join(f"{name}: {text}" for name, text in value.items())
        if value:
            found.append(str(value))
    return found


def _project_path(project: str) -> str:
    project = check_path_value(
        project,
        r"[A-Za-z0-9_][\w.-]*(/[\w.-]+)*",
        "a project's path, such as group/project, or its ID",
    )
    return f"/projects/{quote(project, safe='')}"


def _check_text(text: str):
    """GitLab would run quick actions, such as /merge, with the user's permissions."""
    if any(line.strip().startswith("/") for line in text.splitlines()):
        raise IntegrationError(
            "Lines can't start with /, since GitLab could run them as quick actions."
            " Put other text before it, such as a ` for a path"
        )


def _simplify(item: dict, fields: Sequence[str]) -> dict:
    result = {name: item[name] for name in fields if item.get(name) not in (None, [])}
    if author := item.get("author"):
        result["author"] = author.get("username")
    return result


def _format_note(note: dict) -> dict:
    return _simplify(note, ("author", "created_at", "body", "resolved"))


class GitLabIntegration:
    id: str = "gitlab"
    name: str = "GitLab"
    category: IntegrationCategory = IntegrationCategory.CODE
    summary: str = (
        "Read GitLab issues, merge requests and their changes, create issues, and"
        " add comments."
    )
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField(
            "base_url",
            "GitLab URL",
            "Only needed for your own server, such as https://gitlab.example.com",
            default="https://gitlab.com",
        ),
        IntegrationField("token", "Token", "An access token from GitLab", secret=True),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        def client() -> ApiClient:
            return ApiClient(
                "GitLab",
                f"{get_value('base_url').strip().rstrip('/')}/api/v4",
                _get_details,
                url_name="GitLab URL",
                headers={"PRIVATE-TOKEN": get_value("token").strip()},
                hints=HINTS,
            )

        def get_page(
            path: str, page: int, params: Mapping[str, Any] | None = None
        ) -> tuple[list[dict], dict]:
            """Returns its items, and the next page's number if there is one."""
            gitlab = client()
            params = {"page": page, "per_page": PAGE_SIZE, **(params or {})}
            response = gitlab.request("GET", path, changes=False, params=params)
            more = {"next_page": page + 1} if "next" in response.links else {}
            return gitlab.parse(response), more

        def list_items(
            kind: str, project: str, search: str, state: str, page: int
        ) -> tuple[list[dict], dict]:
            params = {"order_by": "updated_at"}
            if search.strip():
                params["search"] = search
            if state != "all":
                params["state"] = state
            return get_page(f"{_project_path(project)}/{kind}", page, params)

        @tool
        def gitlab_list_issues(
            project: str,
            search: str = "",
            state: Literal["opened", "closed", "all"] = "opened",
            page: Annotated[int, Field(ge=1)] = 1,
        ) -> dict:
            """List a GitLab project's issues, or search their titles and descriptions. project is its path, e.g. group/project, or its ID."""
            issues, more = list_items("issues", project, search, state, page)
            return {"issues": [_simplify(i, ISSUE_FIELDS) for i in issues]} | more

        @tool
        def gitlab_get_issue(project: str, issue: Annotated[int, Field(ge=1)]) -> dict:
            """Get a GitLab issue, with its description and its newest comments (newest first). issue is its number in the project, e.g. 12 for #12."""
            path = f"{_project_path(project)}/issues/{issue}"
            found = client().get(path)
            params = {"sort": "desc", "per_page": MAX_COMMENTS}
            notes, _ = get_page(f"{path}/notes", 1, params)
            return _simplify(found, (*ISSUE_FIELDS, "description")) | {
                "comments": [_format_note(n) for n in notes if not n.get("system")]
            }

        @tool
        def gitlab_list_merge_requests(
            project: str,
            search: str = "",
            state: Literal["opened", "closed", "merged", "all"] = "opened",
            page: Annotated[int, Field(ge=1)] = 1,
        ) -> dict:
            """List a GitLab project's merge requests, or search their titles and descriptions. project is its path, e.g. group/project, or its ID."""
            found, more = list_items("merge_requests", project, search, state, page)
            items = [_simplify(m, MERGE_REQUEST_FIELDS) for m in found]
            return {"merge_requests": items} | more

        @tool
        def gitlab_get_merge_request(
            project: str,
            merge_request: Annotated[int, Field(ge=1)],
            comments_page: Annotated[int, Field(ge=1)] = 1,
        ) -> dict:
            """Get a GitLab merge request, with its description and a page of its comment threads (oldest first). merge_request is its number in the project, e.g. 12 for !12."""
            path = f"{_project_path(project)}/merge_requests/{merge_request}"
            found = client().get(path)
            threads, more = get_page(f"{path}/discussions", comments_page)
            comments = [
                [_format_note(n) for n in thread["notes"] if not n.get("system")]
                for thread in threads
            ]
            return (
                _simplify(found, (*MERGE_REQUEST_FIELDS, "description"))
                | {"threads": [thread for thread in comments if thread]}
                | more
            )

        @tool
        def gitlab_get_changes(
            project: str,
            merge_request: Annotated[int, Field(ge=1)],
            page: Annotated[int, Field(ge=1)] = 1,
        ) -> dict:
            """Get the changed files of a GitLab merge request, as diffs. A diff can be missing if it's collapsed or too large."""
            path = f"{_project_path(project)}/merge_requests/{merge_request}/diffs"
            files, more = get_page(path, page)
            fields = (
                *("old_path", "new_path", "new_file", "renamed_file"),
                *("deleted_file", "collapsed", "too_large", "diff"),
            )
            return {"files": [_simplify(f, fields) for f in files]} | more

        @makes_changes
        @tool
        def gitlab_create_issue(
            project: str, title: str, description: str = ""
        ) -> dict:
            """Create a GitLab issue. The description is Markdown, and its lines can't start with /. Only use this if you were asked to."""
            path = f"{_project_path(project)}/issues"
            _check_text(description)
            issue = client().post(path, {"title": title, "description": description})
            return _simplify(issue, ("iid", "web_url"))

        def add_comment(path: str, comment: str) -> str:
            if not comment.strip():
                raise IntegrationError("The comment is empty")
            _check_text(comment)
            client().post(path, {"body": comment})
            return "Comment added"

        @makes_changes
        @tool
        def gitlab_comment_on_issue(
            project: str, issue: Annotated[int, Field(ge=1)], comment: str
        ) -> str:
            """Add a comment to a GitLab issue. It's Markdown, and its lines can't start with /. Only use this if you were asked to."""
            return add_comment(
                f"{_project_path(project)}/issues/{issue}/notes", comment
            )

        @makes_changes
        @tool
        def gitlab_comment_on_mr(
            project: str, merge_request: Annotated[int, Field(ge=1)], comment: str
        ) -> str:
            """Start a comment thread on a GitLab merge request. It's Markdown, and its lines can't start with /. Only use this if you were asked to."""
            path = f"{_project_path(project)}/merge_requests/{merge_request}"
            # With a fine-grained token, /notes needs permissions for issues
            return add_comment(f"{path}/discussions", comment)

        return [
            gitlab_list_issues,
            gitlab_get_issue,
            gitlab_list_merge_requests,
            gitlab_get_merge_request,
            gitlab_get_changes,
            gitlab_create_issue,
            gitlab_comment_on_issue,
            gitlab_comment_on_mr,
        ]
