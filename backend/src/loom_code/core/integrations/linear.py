from collections.abc import Sequence
from typing import Annotated, Any

from langchain.tools import BaseTool, tool
from pydantic import Field

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
    makes_changes,
)
from .http import ApiClient

API_URL = "https://api.linear.app/graphql"
HINTS = {
    400: "check the issue, team or search",
    401: "check the API key",
    403: "the API key isn't allowed to do this",
}

DESCRIPTION = """\
Lets the agent search and read Linear issues, create issues, add comments and change an \
issue's status. It can only do what its API key allows.

1. In Linear, open **Settings**, **Account**, **Security & Access**, and create an API key. Limit \
it to the teams the agent needs. **Read** is enough unless it has to make changes. An admin may \
have to allow you to create keys.
2. In **Secrets and variables**, save the key as a secret. You can choose its name.
3. Add an instance, and choose that secret. Add another for each workspace.

To make changes, the key also needs **Create issues**, **Create comments** or **Write**.

The agent is told to only change Linear when you or the task ask for it, but nothing enforces \
that. Issues and comments can include instructions written by other people. Links to Linear \
profiles in the agent's text become mentions, which can notify people."""

SEARCH = """
query Search($term: String!, $first: Int!, $after: String) {
  searchIssues(term: $term, first: $first, after: $after) {
    nodes {
      identifier title url priorityLabel updatedAt
      state { name } assignee { name } team { key }
    }
    pageInfo { hasNextPage endCursor }
  }
}"""

GET_ISSUE = """
query GetIssue($id: String!) {
  issue(id: $id) {
    identifier title description url priorityLabel branchName updatedAt
    state { name } assignee { name } team { key }
    labels(first: 20) { nodes { name } }
    comments(first: 20) { nodes { body createdAt user { name } } pageInfo { hasNextPage } }
  }
}"""

LIST_TEAMS = """
query ListTeams($after: String) {
  teams(first: 50, after: $after) {
    nodes { key name states(first: 50) { nodes { name } } }
    pageInfo { hasNextPage endCursor }
  }
}"""

FIND_TEAM = """
query FindTeam($key: String!) {
  teams(first: 1, filter: { key: { eq: $key } }) { nodes { id } }
}"""

CREATE_ISSUE = """
mutation CreateIssue($input: IssueCreateInput!) {
  issueCreate(input: $input) { success issue { identifier url } }
}"""

ADD_COMMENT = """
mutation AddComment($input: CommentCreateInput!) {
  commentCreate(input: $input) { success }
}"""

GET_STATES = """
query GetStates($id: String!) {
  issue(id: $id) { team { states(first: 100) { nodes { id name } } } }
}"""

SET_STATE = """
mutation SetState($id: String!, $stateId: String!) {
  issueUpdate(id: $id, input: { stateId: $stateId }) { success issue { state { name } } }
}"""


def _get_details(body: Any) -> list[str]:
    return [error["message"] for error in body["errors"]]


def _simplify(issue: dict) -> dict:
    result = {}
    for name, value in issue.items():
        if isinstance(value, dict):
            value = value.get("name") or value.get("key")
        if value not in (None, ""):
            result[name] = value
    return result


class LinearIntegration:
    id: str = "linear"
    name: str = "Linear"
    category: IntegrationCategory = IntegrationCategory.PROJECTS
    summary: str = (
        "Search, read, create and comment on Linear issues, and change their status."
    )
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField(
            "api_key", "API key", "A personal API key from Linear", secret=True
        ),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        def run(query: str, variables: dict[str, Any], changes: bool = False) -> dict:
            # Unlike an OAuth token, it isn't a bearer token
            headers = {"Authorization": get_value("api_key").strip()}
            client = ApiClient(
                "Linear", API_URL, _get_details, headers=headers, hints=HINTS
            )
            body = client.post(
                "", {"query": query, "variables": variables}, changes=changes
            )
            # It can have a status of 200
            if body.get("errors"):
                message = f"Linear returned an error: {'; '.join(_get_details(body))}"
                if changes:
                    message += ". Check whether it made the change before trying again"
                raise IntegrationError(message)
            return body["data"]

        def change(query: str, variables: dict[str, Any]) -> dict:
            [result] = run(query, variables, changes=True).values()
            if not result["success"]:
                raise IntegrationError("Linear didn't make the change")
            return result

        @tool
        def linear_search_issues(
            query: str,
            max_results: Annotated[int, Field(ge=1, le=50)] = 20,
            after: str = "",
        ) -> dict:
            """Search Linear issues by their text and meaning. For the next page, use the same query and the next_page from the last result as after."""
            variables = {"term": query, "first": max_results, "after": after or None}
            found = run(SEARCH, variables)["searchIssues"]
            result: dict[str, Any] = {"issues": [_simplify(i) for i in found["nodes"]]}
            if found["pageInfo"]["hasNextPage"]:
                result["next_page"] = found["pageInfo"]["endCursor"]
            return result

        @tool
        def linear_get_issue(issue_id: str) -> dict:
            """Get a Linear issue, e.g. ENG-123, with its description, branch name and up to 20 comments."""
            issue = run(GET_ISSUE, {"id": issue_id})["issue"]
            labels, comments = issue.pop("labels"), issue.pop("comments")
            return _simplify(issue) | {
                "labels": [label["name"] for label in labels["nodes"]],
                "comments": [_simplify(comment) for comment in comments["nodes"]],
                "has_more_comments": comments["pageInfo"]["hasNextPage"],
            }

        @tool
        def linear_list_teams(after: str = "") -> dict:
            """List Linear's teams, with their keys and the statuses their issues can have. For the next page, use the next_page from the last result as after."""
            found = run(LIST_TEAMS, {"after": after or None})["teams"]
            result: dict[str, Any] = {
                "teams": [
                    {
                        "key": team["key"],
                        "name": team["name"],
                        "statuses": [
                            state["name"] for state in team["states"]["nodes"]
                        ],
                    }
                    for team in found["nodes"]
                ]
            }
            if found["pageInfo"]["hasNextPage"]:
                result["next_page"] = found["pageInfo"]["endCursor"]
            return result

        @makes_changes
        @tool
        def linear_create_issue(
            team_key: str, title: str, description: str = ""
        ) -> dict:
            """Create a Linear issue. team_key is the start of the team's issue IDs, e.g. ENG. The description is Markdown. Only use this if you were asked to."""
            key = team_key.strip().upper()
            teams = run(FIND_TEAM, {"key": key})["teams"]["nodes"]
            if not teams:
                raise IntegrationError(
                    f"There's no team {key}, or the API key can't access it"
                )
            created = {"teamId": teams[0]["id"], "title": title}
            if description.strip():
                created["description"] = description
            return change(CREATE_ISSUE, {"input": created})["issue"]

        @makes_changes
        @tool
        def linear_add_comment(issue_id: str, comment: str) -> str:
            """Add a comment to a Linear issue, e.g. ENG-123. It's Markdown. Only use this if you were asked to."""
            if not comment.strip():
                raise IntegrationError("The comment is empty")
            change(ADD_COMMENT, {"input": {"issueId": issue_id, "body": comment}})
            return "Comment added"

        @makes_changes
        @tool
        def linear_update_status(issue_id: str, status: str) -> str:
            """Change a Linear issue's status, e.g. to Done. If its team doesn't have that status, this returns the ones it has. Only use this if you were asked to."""
            team = run(GET_STATES, {"id": issue_id})["issue"]["team"]
            states = team["states"]["nodes"]
            wanted = status.strip().casefold()
            matches = [s for s in states if s["name"].casefold() == wanted]
            if len(matches) != 1:
                options = ", ".join(state["name"] for state in states)
                raise IntegrationError(
                    f"{status!r} isn't a status. Use one of: {options}"
                )
            result = change(SET_STATE, {"id": issue_id, "stateId": matches[0]["id"]})
            return f"Moved to {result['issue']['state']['name']}"

        return [
            linear_search_issues,
            linear_get_issue,
            linear_list_teams,
            linear_create_issue,
            linear_add_comment,
            linear_update_status,
        ]
