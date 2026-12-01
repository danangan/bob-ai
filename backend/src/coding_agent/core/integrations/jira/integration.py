import re
from collections.abc import Sequence
from typing import Annotated, Any

from langchain.tools import BaseTool, tool
from pydantic import Field

from ..base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
    makes_changes,
)
from .adf import from_adf, to_adf
from .client import JiraClient

MAX_COMMENTS = 10
SEARCH_FIELDS = ("summary", "status", "issuetype", "priority", "assignee", "updated")
ISSUE_FIELDS = (
    *SEARCH_FIELDS,
    *("reporter", "labels", "parent", "created", "description"),
)

DESCRIPTION = """\
Lets the agent search and read Jira Cloud issues, create issues, add comments and change \
an issue's status. It has the same access as the account and token you use, so **use an \
account or token that can only do what the agent needs**.

1. [Create an API token](https://id.atlassian.com/manage-profile/security/api-tokens).
2. In **Secrets and variables**, save the token as a secret, and the site URL and email as variables. You can choose their names.
3. Add an instance, and choose which of them it uses. Add another for each site or account.

**Tokens with scopes** need `read:jira-work`, and `write:jira-work` to make changes. Their \
site URL is `https://api.atlassian.com/ex/jira/<cloud ID>`. Your cloud ID is at \
`https://<your site>.atlassian.net/_edge/tenant_info`. \
[About API tokens](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)

The agent is told to only change Jira when you or the task ask for it, but nothing enforces \
that. Issues and comments can include instructions written by other people.

Jira Data Center isn't supported."""


def _issue_path(key: str) -> str:
    # It's part of the URL
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*-[0-9]+", key.strip(), re.ASCII):
        raise IntegrationError(f"{key!r} isn't an issue key, such as PROJ-123")
    return f"/issue/{key.strip().upper()}"


def _simplify(value: Any) -> Any:
    """Only keeps the name of things such as users and statuses."""
    if isinstance(value, dict):
        return value.get("displayName") or value.get("name") or value.get("key")
    return value


def _format_issue(issue: dict) -> dict:
    fields = issue.get("fields") or {}
    result = {"key": issue.get("key")}
    result |= {
        name: _simplify(value)
        for name, value in fields.items()
        if name != "description" and value not in (None, [])
    }
    if description := from_adf(fields.get("description")):
        result["description"] = description
    return result


def _format_comment(comment: dict) -> dict:
    return {
        "author": _simplify(comment.get("author")),
        "created": comment.get("created"),
        "body": from_adf(comment.get("body")),
    }


class JiraIntegration:
    id: str = "jira"
    name: str = "Jira"
    category: IntegrationCategory = IntegrationCategory.PROJECTS
    summary: str = "Search, read, create and comment on Jira Cloud issues, and change their status."
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField(
            "base_url", "Site URL", "Such as https://example.atlassian.net"
        ),
        IntegrationField("email", "Email", "The Atlassian account's email address"),
        IntegrationField(
            "api_token", "API token", "The account's API token", secret=True
        ),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        def client() -> JiraClient:
            return JiraClient(
                get_value("base_url"),
                get_value("email"),
                get_value("api_token"),
            )

        @tool
        def jira_search_issues(
            jql: str,
            max_results: Annotated[int, Field(ge=1, le=50)] = 20,
            next_page_token: str = "",
        ) -> dict:
            """Search Jira issues with JQL. It needs at least one condition, e.g. `project = PROJ AND status != Done ORDER BY updated DESC`. For the next page, use the same JQL and the next_page_token from the last result."""
            params: dict[str, Any] = {
                "jql": jql,
                "maxResults": max_results,
                # It only returns IDs by default
                "fields": ",".join(SEARCH_FIELDS),
            }
            if next_page_token:
                params["nextPageToken"] = next_page_token
            page = client().get("/search/jql", params)
            result = {"issues": [_format_issue(i) for i in page.get("issues") or []]}
            if token := page.get("nextPageToken"):
                result["next_page_token"] = token
            return result

        @tool
        def jira_get_issue(issue_key: str) -> dict:
            """Get a Jira issue, e.g. PROJ-123, with its description and its 10 newest comments (newest first)."""
            path = _issue_path(issue_key)
            jira = client()
            issue = jira.get(path, {"fields": ",".join(ISSUE_FIELDS)})
            comments = jira.get(
                f"{path}/comment", {"orderBy": "-created", "maxResults": MAX_COMMENTS}
            )
            return _format_issue(issue) | {
                "comments": [
                    _format_comment(c) for c in comments.get("comments") or []
                ],
                "total_comments": comments.get("total"),
            }

        @makes_changes
        @tool
        def jira_create_issue(
            project_key: str, issue_type: str, summary: str, description: str = ""
        ) -> dict:
            """Create a Jira issue. issue_type is its name in that project, e.g. Task or Bug. The description is plain text, and can have ``` code blocks. Only use this if you were asked to."""
            fields: dict[str, Any] = {
                "project": {"key": project_key},
                "issuetype": {"name": issue_type},
                "summary": summary,
            }
            if description.strip():
                fields["description"] = to_adf(description)
            return {"key": client().post("/issue", {"fields": fields}).get("key")}

        @makes_changes
        @tool
        def jira_add_comment(issue_key: str, comment: str) -> str:
            """Add a comment to a Jira issue. It's plain text, and can have ``` code blocks. Only use this if you were asked to."""
            if not comment.strip():
                raise IntegrationError("The comment is empty")
            path = _issue_path(issue_key)
            client().post(f"{path}/comment", {"body": to_adf(comment)})
            return "Comment added"

        @makes_changes
        @tool
        def jira_transition_issue(issue_key: str, transition: str) -> str:
            """Change a Jira issue's status. transition is the name of a transition or of the new status, e.g. Done. If it isn't available, this returns the ones that are. Only use this if you were asked to."""
            path = f"{_issue_path(issue_key)}/transitions"
            jira = client()
            available = jira.get(path).get("transitions") or []
            wanted = transition.strip().casefold()
            by_name = [t for t in available if t["name"].casefold() == wanted]
            by_status = [
                t
                for t in available
                if (_simplify(t.get("to")) or "").casefold() == wanted
            ]
            matches = by_name or by_status
            if len(matches) != 1:
                options = ", ".join(
                    f"{t['name']} (to {_simplify(t.get('to'))})" for t in available
                )
                problem = (
                    "matches several transitions" if matches else "isn't available"
                )
                raise IntegrationError(
                    f"{transition!r} {problem}. Available: {options or 'none'}"
                )
            jira.post(path, {"transition": {"id": matches[0]["id"]}})
            return f"Moved to {_simplify(matches[0].get('to')) or matches[0]['name']}"

        return [
            jira_search_issues,
            jira_get_issue,
            jira_create_issue,
            jira_add_comment,
            jira_transition_issue,
        ]
