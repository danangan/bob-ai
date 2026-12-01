from typing import Any
from urllib.parse import urlsplit

import requests

from ..base import IntegrationError

TIMEOUT_SECONDS = 30
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}

_HINTS = {
    401: (
        "check JIRA_EMAIL and JIRA_API_TOKEN, and that the token hasn't expired. A"
        " token with scopes needs a different JIRA_BASE_URL, see the integration's guide"
    ),
    403: "the account or token isn't allowed to do this",
    404: "it doesn't exist, or the account can't see it",
}


def _check_base_url(url: str) -> str:
    try:
        parts = urlsplit(url.strip())
        host = parts.hostname
    except ValueError:
        host = None
    if not host or parts.username or parts.password or parts.query or parts.fragment:
        raise IntegrationError("JIRA_BASE_URL isn't a valid URL")
    # The token would be sent without encryption
    if parts.scheme != "https" and not (parts.scheme == "http" and host in LOCAL_HOSTS):
        raise IntegrationError("JIRA_BASE_URL has to start with https://")
    return url.strip().rstrip("/")


def _error_details(response: requests.Response) -> str:
    try:
        body = response.json()
        fields = [
            f"{name}: {text}" for name, text in (body.get("errors") or {}).items()
        ]
        return "; ".join([*(body.get("errorMessages") or []), *fields])
    except ValueError, AttributeError, TypeError:
        return ""


class JiraClient:
    """For version 3 of Jira Cloud's REST API.
    https://developer.atlassian.com/cloud/jira/platform/rest/v3/"""

    def __init__(self, base_url: str, email: str, api_token: str):
        self._base_url = _check_base_url(base_url)
        self._auth = (email.strip(), api_token.strip())

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, body: dict[str, Any]) -> Any:
        return self._request("POST", path, json=body)

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = requests.request(
                method,
                f"{self._base_url}/rest/api/3{path}",
                auth=self._auth,
                headers={"Accept": "application/json"},
                timeout=TIMEOUT_SECONDS,
                # They could send the request to another site
                allow_redirects=False,
                **kwargs,
            )
        except (requests.RequestException, UnicodeError) as e:
            message = f"Could not get a response from Jira ({type(e).__name__})"
            if method != "GET":
                message += (
                    ". It may still have made the change, so check before trying again"
                )
            raise IntegrationError(message) from e

        if response.ok and not response.is_redirect:
            return self._parse(response, method)
        raise IntegrationError(self._describe_error(response))

    def _parse(self, response: requests.Response, method: str) -> Any:
        if not 200 <= response.status_code < 300:
            raise IntegrationError(
                f"Unexpected response from Jira ({response.status_code}), check"
                " JIRA_BASE_URL"
            )
        if response.status_code == 204:
            return None
        try:
            return response.json()
        except ValueError as e:
            message = "Jira's response isn't JSON, check JIRA_BASE_URL"
            if method != "GET":
                message += ". It may have made the change, so check before trying again"
            raise IntegrationError(message) from e

    def _describe_error(self, response: requests.Response) -> str:
        status = response.status_code
        if response.is_redirect:
            return f"Jira redirected the request ({status}), check JIRA_BASE_URL"
        message = f"Jira returned an error ({status})"
        if status == 429:
            wait = response.headers.get("Retry-After")
            return f"{message}: too many requests" + (
                f", try again in {wait} seconds" if wait else ""
            )
        details = [d for d in (_error_details(response), _HINTS.get(status)) if d]
        if status >= 500 and response.request.method != "GET":
            details.append(
                "it may still have made the change, so check before trying again"
            )
        return f"{message}: {'. '.join(details)}" if details else message
