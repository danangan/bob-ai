from typing import Any

from ..http import ApiClient

HINTS = {
    401: (
        "check the email and API token, and that the token hasn't expired. A"
        " token with scopes needs a different site URL, see the integration's guide"
    ),
    403: "the account or token isn't allowed to do this",
    404: "it doesn't exist, or the account can't see it",
}


def _get_details(body: Any) -> list[str]:
    fields = [f"{name}: {text}" for name, text in (body.get("errors") or {}).items()]
    return [*(body.get("errorMessages") or []), *fields]


def create_client(base_url: str, email: str, api_token: str) -> ApiClient:
    """For version 3 of Jira Cloud's REST API. The paths start with /rest/api/3.
    https://developer.atlassian.com/cloud/jira/platform/rest/v3/"""
    return ApiClient(
        "Jira",
        base_url,
        _get_details,
        url_name="site URL",
        auth=(email.strip(), api_token.strip()),
        hints=HINTS,
    )
