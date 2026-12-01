from collections.abc import Sequence
from typing import Any, Literal

from langchain.tools import BaseTool, tool

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationField,
    makes_changes,
)
from .http import ApiClient, check_path_value

PAGE_SIZE = 25
MAX_FRAMES = 20
HINTS = {
    401: "check the token, and the Sentry URL",
    403: "the token isn't allowed to do this",
    404: "it doesn't exist, or the token can't access it. Check the organization too",
}
ISSUE_FIELDS = (
    *("id", "shortId", "title", "culprit", "status", "priority", "level"),
    *("count", "userCount", "firstSeen", "lastSeen", "permalink"),
)

DESCRIPTION = """\
Lets the agent search Sentry issues, read an issue's latest error and stack trace, and change \
an issue's status. It can't delete or merge issues, or start Sentry's own fixes.

1. In Sentry, create a token with `org:read` and `event:read`. To change statuses, it also \
needs `event:write`. An **internal integration** is limited to one organization, but needs a \
Manager or Admin to create it. A **personal token** can access all of your organizations. \
[About tokens](https://docs.sentry.io/account/auth-tokens/)
2. In **Secrets and variables**, save the token as a secret, and your organization's slug as a \
variable. It's in your organization's URL. If your data is in the EU, also save \
`https://de.sentry.io` as a variable. For your own server, save its URL. You can choose their names.
3. Add an instance, and choose which of them it uses. Add another for each organization.

The agent gets error messages and code from stack traces. It doesn't get events' users, \
requests, cookies, headers or local variables. **Error messages and code can still include \
private data**, or instructions written by other people. The agent is told to only change \
Sentry when you or the task ask for it, but nothing enforces that."""


def _get_details(body: Any) -> list[str]:
    detail = body.get("detail")
    return [detail.get("message") if isinstance(detail, dict) else detail]


def _simplify(issue: dict) -> dict:
    result = {name: issue[name] for name in ISSUE_FIELDS if issue.get(name) is not None}
    if project := issue.get("project"):
        result["project"] = project.get("slug")
    return result


def _format_frame(frame: dict) -> dict:
    """Leaves out local variables, which can be private."""
    result = {
        "file": frame.get("filename") or frame.get("module"),
        "line": frame.get("lineNo"),
        "function": frame.get("function"),
        "in_app": frame.get("inApp"),
    }
    if frame.get("inApp"):
        context = frame.get("context") or []
        result["code"] = "\n".join(f"{line}: {code}" for line, code in context)
    return {name: value for name, value in result.items() if value not in (None, "")}


def _format_event(event: dict) -> dict:
    """Only keeps what's listed here, since events also have users and requests."""
    exceptions = []
    for entry in event.get("entries") or []:
        if entry.get("type") != "exception":
            continue
        for value in (entry.get("data") or {}).get("values") or []:
            frames = (value.get("stacktrace") or {}).get("frames") or []
            exceptions.append(
                {
                    "type": value.get("type"),
                    "message": value.get("value"),
                    # The last ones are closest to the error
                    "frames": [_format_frame(f) for f in frames[-MAX_FRAMES:]],
                    "omitted_frames": max(len(frames) - MAX_FRAMES, 0),
                }
            )
    return {
        "id": event.get("eventID"),
        "title": event.get("title"),
        "date": event.get("dateCreated"),
        "platform": event.get("platform"),
        "release": (event.get("release") or {}).get("version"),
        "exceptions": exceptions,
    }


class SentryIntegration:
    id: str = "sentry"
    name: str = "Sentry"
    category: IntegrationCategory = IntegrationCategory.MONITORING
    summary: str = (
        "Search Sentry issues, read errors and their stack traces, and change an"
        " issue's status."
    )
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField(
            "base_url",
            "Sentry URL",
            "Only needed for data in the EU or your own server, such as"
            " https://de.sentry.io",
            default="https://sentry.io",
        ),
        IntegrationField("organization", "Organization", "Its slug, such as my-team"),
        IntegrationField("token", "Token", "From Sentry", secret=True),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        def client() -> ApiClient:
            organization = check_path_value(
                get_value("organization"),
                r"[A-Za-z0-9_][A-Za-z0-9_-]*",
                "an organization's slug, such as my-team",
            )
            base_url = get_value("base_url").strip().rstrip("/")
            return ApiClient(
                "Sentry",
                f"{base_url}/api/0/organizations/{organization}/issues",
                _get_details,
                url_name="Sentry URL",
                headers={"Authorization": f"Bearer {get_value('token').strip()}"},
                hints=HINTS,
            )

        def issue_path(issue_id: str) -> str:
            description = "an issue's id, which is a number. Search for its shortId"
            return f"/{check_path_value(issue_id, r'[0-9]+', description)}"

        @tool
        def sentry_search_issues(
            query: str = "is:unresolved",
            period: Literal["24h", "7d", "14d", "30d", "90d"] = "14d",
            cursor: str = "",
        ) -> dict:
            """Search Sentry issues that had errors in the period, e.g. `is:unresolved project:web TypeError`. The query can also be a shortId, e.g. WEB-1A. For the next page, use the same query and period, and the next_page from the last result as cursor."""
            params: dict[str, Any] = {
                # Without a query, it only finds unresolved issues
                "query": query,
                "statsPeriod": period,
                "limit": PAGE_SIZE,
                "shortIdLookup": 1,
            }
            if cursor:
                params["cursor"] = cursor
            sentry = client()
            response = sentry.request("GET", "/", changes=False, params=params)
            issues = [_simplify(issue) for issue in sentry.parse(response)]
            result: dict[str, Any] = {"issues": issues}
            # There's always a next link, even if it has no results
            following = response.links.get("next") or {}
            if following.get("results") == "true" and following.get("cursor"):
                result["next_page"] = following["cursor"]
            return result

        @tool
        def sentry_get_issue(issue_id: str) -> dict:
            """Get a Sentry issue and its latest error, with the stack trace. issue_id is the id from a search, which is a number."""
            path = issue_path(issue_id)
            sentry = client()
            issue = sentry.get(f"{path}/")
            event = sentry.get(f"{path}/events/latest/")
            return _simplify(issue) | {"latest_event": _format_event(event)}

        @makes_changes
        @tool
        def sentry_update_status(
            issue_id: str, status: Literal["resolved", "unresolved", "ignored"]
        ) -> str:
            """Change a Sentry issue's status. issue_id is the id from a search, which is a number. Only use this if you were asked to."""
            client().put(f"{issue_path(issue_id)}/", {"status": status})
            return f"Changed to {status}"

        return [sentry_search_issues, sentry_get_issue, sentry_update_status]
