"""Sends integrations' requests."""

import re
from collections.abc import Callable, Collection, Mapping
from typing import Any
from urllib.parse import urlsplit

import requests
from requests.auth import AuthBase

from .base import IntegrationError

TIMEOUT_SECONDS = 30
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
MAX_DETAIL_CHARS = 1000

GetDetails = Callable[[Any], list[str]]
"""Returns the messages in an error's JSON. It can raise an error for other JSON."""


def check_base_url(url: str, name: str) -> str:
    try:
        parts = urlsplit(url.strip())
        host = parts.hostname
    except ValueError:
        host = None
    if not host or parts.username or parts.password or parts.query or parts.fragment:
        raise IntegrationError(f"The {name} isn't a valid URL")
    # The secret would be sent without encryption
    if parts.scheme != "https" and not (parts.scheme == "http" and host in LOCAL_HOSTS):
        raise IntegrationError(f"The {name} has to start with https://")
    return url.strip().rstrip("/")


def check_path_value(value: str | int, pattern: str, description: str) -> str:
    """For values in a request's path. Otherwise, they could change which one it is."""
    text = str(value).strip()
    if not re.fullmatch(pattern, text, re.ASCII):
        raise IntegrationError(f"{text!r} isn't {description}")
    return text


class ApiClient:
    """Its errors are for the agent, and don't include the request."""

    def __init__(
        self,
        service: str,
        base_url: str,
        get_details: GetDetails,
        *,
        url_name: str | None = None,
        headers: Mapping[str, str] | None = None,
        auth: tuple[str, str] | None = None,
        hints: Mapping[int, str] | None = None,
    ):
        """`url_name` is the field that has the URL, if the user chooses it. `hints` say
        what each status usually means."""
        self._service = service
        self._base_url = check_base_url(base_url, url_name or "URL")
        self._check_url = f", check the {url_name}" if url_name else ""
        self._headers = {"Accept": "application/json", **(headers or {})}
        self._auth = auth
        self._hints = hints or {}
        self._get_details = get_details

    def get(self, path: str, params: Mapping[str, Any] | None = None) -> Any:
        return self.parse(self.request("GET", path, changes=False, params=params))

    def post(self, path: str, body: Mapping[str, Any], *, changes: bool = True) -> Any:
        response = self.request("POST", path, changes=changes, json=body)
        return self.parse(response, changes=changes)

    def put(self, path: str, body: Mapping[str, Any]) -> Any:
        return self.parse(self.request("PUT", path, changes=True, json=body), True)

    def request(
        self,
        method: str,
        path: str,
        *,
        changes: bool,
        allowed_errors: Collection[int] = (),
        **kwargs: Any,
    ) -> requests.Response:
        """`changes` is whether it changes something. Returns responses with an error
        status only if it's in `allowed_errors`."""
        try:
            response = requests.request(
                method,
                f"{self._base_url}{path}",
                auth=self._auth or _NoAuth(),
                headers=self._headers,
                timeout=TIMEOUT_SECONDS,
                # They could send the request to another site
                allow_redirects=False,
                **kwargs,
            )
        except (requests.RequestException, UnicodeError) as e:
            message = (
                f"Could not get a response from {self._service} ({type(e).__name__})"
            )
            if changes:
                message += (
                    ". It may still have made the change, so check before trying again"
                )
            raise IntegrationError(message) from e

        status = response.status_code
        if status in allowed_errors:
            return response
        if response.is_redirect or not response.ok:
            raise IntegrationError(self._describe_error(response, changes))
        if not 200 <= status < 300:
            raise IntegrationError(
                f"Unexpected response from {self._service} ({status}){self._check_url}"
            )
        return response

    def parse(self, response: requests.Response, changes: bool = False) -> Any:
        if response.status_code == 204:
            return None
        try:
            return response.json()
        except ValueError as e:
            message = f"{self._service}'s response isn't JSON{self._check_url}"
            if changes:
                message += ". It may have made the change, so check before trying again"
            raise IntegrationError(message) from e

    def _describe_error(self, response: requests.Response, changes: bool) -> str:
        status = response.status_code
        if response.is_redirect:
            return f"{self._service} redirected the request ({status}){self._check_url}"
        message = f"{self._service} returned an error ({status})"
        if status == 429:
            wait = response.headers.get("Retry-After")
            return f"{message}: too many requests" + (
                f", try again in {wait} seconds" if wait else ""
            )
        try:
            found = [str(d) for d in self._get_details(response.json()) if d]
        except ValueError, AttributeError, TypeError, KeyError, IndexError:
            found = []
        details = ["; ".join(found)[:MAX_DETAIL_CHARS], self._hints.get(status, "")]
        if status >= 500 and changes:
            details.append(
                "it may still have made the change, so check before trying again"
            )
        details = [detail for detail in details if detail]
        return f"{message}: {'. '.join(details)}" if details else message


class _NoAuth(AuthBase):
    """Otherwise, requests could replace the Authorization header with a login from the
    user's .netrc file."""

    def __call__(self, r: requests.PreparedRequest) -> requests.PreparedRequest:
        return r
