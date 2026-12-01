import re
from collections.abc import Sequence
from html import escape
from typing import Any
from urllib.parse import parse_qs, urlsplit

from langchain.tools import BaseTool, tool

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
    makes_changes,
)
from .http import ApiClient, check_path_value

API = "/wiki/api/v2"
PAGE_SIZE = 20
HINTS = {
    401: (
        "check the email and API token, and that the token hasn't expired. A"
        " token with scopes needs a different site URL, see the integration's guide"
    ),
    403: "the account or token isn't allowed to do this",
    404: "it doesn't exist, or the account can't see it",
}

DESCRIPTION = """\
Lets the agent search and read Confluence Cloud pages and their comments, create pages and \
add comments. It can't edit or delete existing pages. It has the same access as the account \
and token you use, so **use an account or token that can only do what the agent needs**.

1. [Create an API token](https://id.atlassian.com/manage-profile/security/api-tokens).
2. In **Secrets and variables**, save the token as a secret, and the site URL and email as \
variables. You can choose their names. They can be the same ones you use for Jira.
3. Add an instance, and choose which of them it uses. Add another for each site or account.

**Tokens with scopes** need `search:confluence`, `read:page:confluence` and \
`read:comment:confluence`. To create pages, they also need `read:space:confluence` and \
`write:page:confluence`. To add comments, they also need `write:comment:confluence`. Their site \
URL is `https://api.atlassian.com/ex/confluence/<cloud ID>`. Your cloud ID is at \
`https://<your site>.atlassian.net/_edge/tenant_info`. **Searching with these tokens hasn't been \
tested.** If it doesn't work, use a token without scopes and your normal site URL.

The agent is told to only change Confluence when you or the task ask for it, but nothing \
enforces that. Pages and comments can include instructions written by other people.

Confluence Data Center isn't supported."""


def _get_details(body: Any) -> list[str]:
    if body.get("message"):
        return [body["message"]]
    return [
        ": ".join(error[key] for key in ("title", "detail") if error.get(key))
        for error in body["errors"]
    ]


def _check_id(page_id: str) -> str:
    return check_path_value(page_id, r"[0-9]+", "a page ID, which is a number")


def _next_page(body: dict) -> dict:
    # Only its cursor, since its host and path could be different
    link = (body.get("_links") or {}).get("next") or ""
    cursor = parse_qs(urlsplit(link).query).get("cursor")
    return {"next_page": cursor[0]} if cursor else {}


def _to_storage(text: str) -> dict:
    """Keeps paragraphs and line breaks. Anything else stays as text."""
    paragraphs = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    value = "".join(
        f"<p>{escape(p).replace(chr(10), '<br/>')}</p>" for p in paragraphs if p
    )
    return {"representation": "storage", "value": value}


def _get_storage(item: dict) -> str:
    return ((item.get("body") or {}).get("storage") or {}).get("value") or ""


class ConfluenceIntegration:
    id: str = "confluence"
    name: str = "Confluence"
    category: IntegrationCategory = IntegrationCategory.DOCS
    summary: str = (
        "Search, read and create Confluence Cloud pages, and read and add comments."
    )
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
        def client() -> ApiClient:
            # People often copy it with /wiki, which is also in the paths
            base_url = get_value("base_url").strip().rstrip("/").removesuffix("/wiki")
            auth = (get_value("email").strip(), get_value("api_token").strip())
            return ApiClient(
                "Confluence",
                base_url,
                _get_details,
                url_name="site URL",
                auth=auth,
                hints=HINTS,
            )

        @tool
        def confluence_search(cql: str, cursor: str = "") -> dict:
            """Search Confluence with CQL, e.g. `type = page AND space = DEV AND text ~ "deploy"`. For the next page, use the same CQL and the next_page from the last result as cursor."""
            params: dict[str, Any] = {"cql": cql, "limit": PAGE_SIZE}
            if cursor:
                params["cursor"] = cursor
            body = client().get("/wiki/rest/api/search", params)
            results = [
                {
                    "id": (item.get("content") or {}).get("id"),
                    "type": (item.get("content") or {}).get("type")
                    or item.get("entityType"),
                    "title": item.get("title"),
                    "excerpt": item.get("excerpt"),
                    "updated": item.get("lastModified"),
                }
                for item in body.get("results") or []
            ]
            return {"results": results} | _next_page(body)

        @tool
        def confluence_get_page(page_id: str) -> dict:
            """Get a Confluence page. Its content is in Confluence's storage format, which is like HTML."""
            params = {"body-format": "storage"}
            page = client().get(f"{API}/pages/{_check_id(page_id)}", params)
            return {
                "id": page.get("id"),
                "title": page.get("title"),
                "space_id": page.get("spaceId"),
                "parent_id": page.get("parentId"),
                "version": (page.get("version") or {}).get("number"),
                "content": _get_storage(page),
            }

        @tool
        def confluence_list_comments(
            page_id: str, inline: bool = False, cursor: str = ""
        ) -> dict:
            """List the comments below a Confluence page, or the ones on its text if inline is true. It doesn't include replies. For the next page, use the next_page from the last result as cursor."""
            kind = "inline" if inline else "footer"
            params: dict[str, Any] = {"body-format": "storage", "limit": PAGE_SIZE}
            if cursor:
                params["cursor"] = cursor
            body = client().get(
                f"{API}/pages/{_check_id(page_id)}/{kind}-comments", params
            )
            comments = [
                {
                    "created": (comment.get("version") or {}).get("createdAt"),
                    "content": _get_storage(comment),
                }
                for comment in body.get("results") or []
            ]
            return {"comments": comments} | _next_page(body)

        @makes_changes
        @tool
        def confluence_create_page(
            space_key: str, title: str, text: str, parent_id: str = ""
        ) -> dict:
            """Create and publish a Confluence page. space_key is the space's key, e.g. DEV. Use plain text, since Markdown isn't formatted. Without a parent_id, it's below the space's home page. Only use this if you were asked to."""
            confluence = client()
            key = space_key.strip()
            spaces = confluence.get(f"{API}/spaces", {"keys": key}).get("results")
            if not spaces:
                raise IntegrationError(
                    f"There's no space {key}, or the account can't see it"
                )
            body = {
                "spaceId": spaces[0]["id"],
                "status": "current",
                "title": title,
                "body": _to_storage(text),
            }
            if parent_id:
                body["parentId"] = _check_id(parent_id)
            page = confluence.post(f"{API}/pages", body)
            return {"id": page.get("id"), "title": page.get("title")}

        @makes_changes
        @tool
        def confluence_add_comment(page_id: str, comment: str) -> str:
            """Add a comment below a Confluence page. Use plain text, since Markdown isn't formatted. Only use this if you were asked to."""
            if not comment.strip():
                raise IntegrationError("The comment is empty")
            body = {"pageId": _check_id(page_id), "body": _to_storage(comment)}
            client().post(f"{API}/footer-comments", body)
            return "Comment added"

        return [
            confluence_search,
            confluence_get_page,
            confluence_list_comments,
            confluence_create_page,
            confluence_add_comment,
        ]
