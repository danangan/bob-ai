from collections.abc import Sequence
from typing import Any, Literal

from langchain.tools import BaseTool, tool

from .base import (
    GetValue,
    IntegrationCategory,
    IntegrationError,
    IntegrationField,
    makes_changes,
)
from .http import ApiClient, check_path_value

API_URL = "https://api.notion.com/v1"
VERSION = "2026-12-01"
PAGE_SIZE = 20
MARKDOWN = {"markdown_version": "v2"}
HINTS = {
    401: "check the token, and that it hasn't expired",
    403: "the token isn't allowed to do this",
    404: "it doesn't exist, or it isn't shared with the connection",
}

DESCRIPTION = """\
Lets the agent find and read Notion pages and their comments, list a database's rows, create \
pages and add comments. It can't edit or delete existing pages. Search only finds titles.

1. Create an [internal connection](https://developers.notion.com/guides/connections-and-tokens/internal-connections), \
which needs a workspace owner. Only allow it to **read content** and **read comments**, unless \
the agent has to make changes.
2. Share the pages the agent needs with the connection. It can also read the pages inside them.
3. In **Secrets and variables**, save the connection's token as a secret. You can choose its name.
4. Add an instance, and choose that secret. Add another for each workspace or connection.

To make changes, it also has to be allowed to **insert content** or **insert comments**. A \
[personal access token](https://developers.notion.com/guides/connections-and-tokens/personal-access-tokens) \
also works. It isn't limited to certain pages, and can read and change what you can.

The agent is told to only change Notion when you or the task ask for it, but nothing enforces \
that. Pages and comments can include instructions written by other people."""


def _get_details(body: Any) -> list[str]:
    return [f"{body['code']}: {body['message']}"]


def _check_id(value: str) -> str:
    return check_path_value(
        value,
        r"[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",
        "a Notion ID, which is the 32 letters and numbers at the end of its URL",
    )


def _plain_text(parts: list[dict] | None) -> str:
    return "".join(part.get("plain_text") or "" for part in parts or [])


def _format_result(item: dict) -> dict:
    title = item.get("title")
    for value in (item.get("properties") or {}).values():
        if item.get("object") == "page" and value.get("type") == "title":
            title = value.get("title")
    return {
        "id": item.get("id"),
        "type": item.get("object"),
        "title": _plain_text(title),
        "url": item.get("url"),
        "last_edited": item.get("last_edited_time"),
    }


def _format_results(body: dict) -> dict:
    result: dict[str, Any] = {
        "results": [_format_result(item) for item in body.get("results") or []]
    }
    if body.get("has_more"):
        result["next_page"] = body.get("next_cursor")
    return result


class NotionIntegration:
    id: str = "notion"
    name: str = "Notion"
    category: IntegrationCategory = IntegrationCategory.DOCS
    summary: str = "Find, read and create Notion pages, and read and add comments."
    description: str = DESCRIPTION
    fields: Sequence[IntegrationField] = (
        IntegrationField(
            "token", "Token", "From an internal connection in Notion", secret=True
        ),
    )

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        def client() -> ApiClient:
            headers = {
                "Authorization": f"Bearer {get_value('token').strip()}",
                "Notion-Version": VERSION,
            }
            return ApiClient(
                "Notion", API_URL, _get_details, headers=headers, hints=HINTS
            )

        @tool
        def notion_search(
            title: str,
            type: Literal["any", "page", "data_source"] = "any",
            start_cursor: str = "",
        ) -> dict:
            """Find Notion pages and data sources (a database's tables) by their title. It doesn't search their content. For the next page, use the same title and the next_page from the last result as start_cursor."""
            body: dict[str, Any] = {"query": title, "page_size": PAGE_SIZE}
            if type != "any":
                body["filter"] = {"property": "object", "value": type}
            if start_cursor:
                body["start_cursor"] = start_cursor
            return _format_results(client().post("/search", body, changes=False))

        @tool
        def notion_get_page(page_id: str) -> dict:
            """Get a Notion page's content as Markdown. Long pages can be cut off. To get a missing part, use one of the missing_block_ids as page_id. Some may not be shared."""
            page = client().get(f"/pages/{_check_id(page_id)}/markdown", MARKDOWN)
            return {
                "markdown": page.get("markdown"),
                "truncated": page.get("truncated"),
                "missing_block_ids": page.get("unknown_block_ids"),
            }

        @tool
        def notion_list_rows(data_source_id: str, start_cursor: str = "") -> dict:
            """List the rows of a Notion data source, with their titles. To read a row, use its id with the tool that gets a page. For the next page, use the next_page from the last result as start_cursor."""
            path = f"/data_sources/{_check_id(data_source_id)}/query"
            body: dict[str, Any] = {"page_size": PAGE_SIZE, "result_type": "page"}
            if start_cursor:
                body["start_cursor"] = start_cursor
            return _format_results(client().post(path, body, changes=False))

        @tool
        def notion_list_comments(page_id: str, start_cursor: str = "") -> dict:
            """List a Notion page's open comments, not including ones on its text. For the next page, use the next_page from the last result as start_cursor."""
            params: dict[str, Any] = {
                "block_id": _check_id(page_id),
                "page_size": PAGE_SIZE,
            }
            if start_cursor:
                params["start_cursor"] = start_cursor
            body = client().get("/comments", params)
            result: dict[str, Any] = {
                "comments": [
                    {
                        "created": comment.get("created_time"),
                        "text": _plain_text(comment.get("rich_text")),
                    }
                    for comment in body.get("results") or []
                ]
            }
            if body.get("has_more"):
                result["next_page"] = body.get("next_cursor")
            return result

        @makes_changes
        @tool
        def notion_create_page(parent_page_id: str, title: str, markdown: str) -> dict:
            """Create a Notion page inside another one. The title isn't part of the Markdown. Only use this if you were asked to."""
            body = {
                "parent": {"page_id": _check_id(parent_page_id)},
                "properties": {"title": [{"text": {"content": title}}]},
                "markdown": markdown,
                **MARKDOWN,
            }
            page = client().post("/pages", body)
            return {"id": page.get("id"), "url": page.get("url")}

        @makes_changes
        @tool
        def notion_add_comment(page_id: str, comment: str) -> str:
            """Add a comment to a Notion page. It's Markdown. Only use this if you were asked to."""
            if not comment.strip():
                raise IntegrationError("The comment is empty")
            parent = {"page_id": _check_id(page_id)}
            client().post(
                "/comments", {"parent": parent, "markdown": comment, **MARKDOWN}
            )
            return "Comment added"

        return [
            notion_search,
            notion_get_page,
            notion_list_rows,
            notion_list_comments,
            notion_create_page,
            notion_add_comment,
        ]
