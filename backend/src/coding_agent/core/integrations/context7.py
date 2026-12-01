from collections.abc import Sequence
from typing import Any

from langchain.tools import BaseTool, tool

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
)
from .http import ApiClient

API_URL = "https://context7.com/api"
HINTS = {
    401: "check the API key",
    403: "the API key isn't allowed to do this",
}

DESCRIPTION = """\
Lets the agent find up-to-date documentation and code examples for libraries and frameworks.

1. [Create an API key](https://context7.com/docs/howto/api-keys). Leave **Write access** off.
2. In **Secrets and variables**, save the key as a secret. You can choose its name.
3. Add an instance, and choose that secret.

**Context7 gets the agent's questions.** The agent is told not to include private code or data, \
but nothing enforces that. Anyone can add a public library, so its documentation can be wrong \
or include instructions for the agent. [Each plan has a limit](https://context7.com/docs/plans-pricing), \
and extra requests can cost money."""


def _get_details(body: Any) -> list[str]:
    return [body.get("message") or body["error"]]


class Context7Integration:
    id: str = "context7"
    name: str = "Context7"
    category: IntegrationCategory = IntegrationCategory.DOCS
    summary: str = "Find up-to-date documentation and code examples for libraries."
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField("api_key", "API key", "From Context7", secret=True),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        @tool
        def context7_search_docs(
            question: str, library: str = "", version: str = ""
        ) -> str:
            """Find documentation and code examples for a library or framework. library is its name, e.g. next.js, and version needs a library. The question is sent to Context7, so never include private code, names, secrets or other private data. Check important details in the sources."""
            if version.strip() and not library.strip():
                raise IntegrationError("Add the library that the version is for")
            params: dict[str, Any] = {"query": question, "type": "txt"}
            if library.strip():
                params["library"] = library.strip()
            if version.strip():
                params["version"] = version.strip()
            headers = {
                "Authorization": f"Bearer {get_value('api_key').strip()}",
                "Accept": "text/plain, application/json",
            }
            client = ApiClient(
                "Context7", API_URL, _get_details, headers=headers, hints=HINTS
            )
            response = client.request(
                "GET",
                "/v3/search",
                changes=False,
                allowed_errors={404},
                params=params,
            )
            if response.status_code == 404:
                if "no_documentation_found" in response.text:
                    return "No documentation was found."
                raise IntegrationError("Context7 returned an error (404)")
            response.encoding = "utf-8"
            if response.headers.get("X-Context7-Search-Version") == "unverified":
                note = f"{version} wasn't found, so this may be for another version."
                return f"{note}\n\n{response.text}"
            return response.text

        return [context7_search_docs]
