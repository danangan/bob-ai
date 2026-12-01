"""Converts text to and from the Atlassian Document Format (ADF).
https://developer.atlassian.com/cloud/jira/platform/apis/document/structure/"""

import re
from typing import Any

_CODE_BLOCK = re.compile(
    r"^```([\w+-]*)\n(.*?)\n?^```[ \t]*$", re.DOTALL | re.MULTILINE
)

_BLOCKS = {
    *("blockquote", "codeBlock", "heading", "listItem", "mediaSingle", "panel"),
    *("paragraph", "rule", "tableRow", "taskItem", "decisionItem"),
}


def _paragraph(text: str) -> dict:
    content: list[dict] = []
    for line in text.split("\n"):
        if content:
            content.append({"type": "hardBreak"})
        if line:
            content.append({"type": "text", "text": line})
    return {"type": "paragraph", "content": content}


def _code_block(language: str, code: str) -> dict:
    block: dict[str, Any] = {"type": "codeBlock"}
    if language:
        block["attrs"] = {"language": language}
    if code:
        block["content"] = [{"type": "text", "text": code}]
    return block


def to_adf(text: str) -> dict:
    """Keeps paragraphs, line breaks and fenced code blocks. Other Markdown stays as
    text."""
    content = []
    # Text, then the language and code of each block and the text after it
    parts = _CODE_BLOCK.split(text.replace("\r\n", "\n"))
    for i in range(0, len(parts), 3):
        if i:
            content.append(_code_block(parts[i - 2], parts[i - 1]))
        paragraphs = re.split(r"\n\s*\n", parts[i].strip())
        content += [_paragraph(p) for p in paragraphs if p]
    return {"type": "doc", "version": 1, "content": content}


def _inline(node: dict) -> str | None:
    attrs = node.get("attrs") or {}
    match node.get("type"):
        case "text":
            text = node.get("text", "")
            for mark in node.get("marks") or []:
                href = (mark.get("attrs") or {}).get("href")
                if mark.get("type") == "link" and href and href != text:
                    return f"[{text}]({href})"
            return text
        case "hardBreak":
            return "\n"
        case "mention" | "status":
            return attrs.get("text", "")
        case "emoji":
            return attrs.get("text") or attrs.get("shortName", "")
        case "inlineCard" | "blockCard" | "embedCard":
            return attrs.get("url", "")
        case "media" | "mediaInline":
            return "[attachment]"
    return None


def _to_text(node: dict) -> str:
    if (inline := _inline(node)) is not None:
        return inline
    text = "".join(_to_text(child) for child in node.get("content") or [])
    match node.get("type"):
        case "codeBlock":
            language = (node.get("attrs") or {}).get("language") or ""
            text = f"```{language}\n{text}\n```"
        case "listItem" | "taskItem" | "decisionItem":
            text = "- " + text.strip().replace("\n", "\n  ")
        case "tableCell" | "tableHeader":
            return text.strip().replace("\n", " ") + " | "
        case "rule":
            text = "---"
    return f"{text}\n" if node.get("type") in _BLOCKS else text


def from_adf(document: Any) -> str:
    """Keeps the text of anything it doesn't know."""
    if not isinstance(document, dict):
        return document if isinstance(document, str) else ""
    return _to_text(document).strip()
