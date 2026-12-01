"""What an integration has to provide. See backend/docs/integrations.md."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from langchain.tools import BaseTool

GetValue = Callable[[str], str]
"""Returns the current value of one of the integration's fields, for one instance. Raises
IntegrationError if it can't be used."""


class IntegrationStatus(StrEnum):
    ENABLED = "enabled"
    DISABLED = "disabled"


class IntegrationCategory(StrEnum):
    """Shown to the user, in this order."""

    PROJECTS = "Projects"
    DOCS = "Docs and design"
    MESSAGING = "Messaging"
    CODE = "Code and deployment"
    MONITORING = "Monitoring"
    SEARCH = "Web search"


class IntegrationError(Exception):
    """The agent and the logs get its message, so it can't include secrets."""


@dataclass(frozen=True)
class IntegrationField:
    """The user links it to one of their secrets or variables, in each instance."""

    key: str
    """Lowercase, such as `api_token`. Don't change it, since instances use it."""
    label: str
    description: str
    secret: bool = False
    """Whether it can only be linked to a secret."""
    default: str | None = None
    """Used if it isn't linked. Without a default, it has to be."""


class Integration(Protocol):
    """A template. The user can create several instances of it, such as one for each
    account, and each one has its own tools."""

    id: str
    """Lowercase, such as `jira`. Don't change it, since instances use it."""
    name: str
    category: IntegrationCategory
    summary: str
    """What the agent can do with it, in one sentence."""
    description: str
    """A guide for the user, as Markdown."""
    fields: Sequence[IntegrationField]

    def create_tools(self, get_value: GetValue) -> list[BaseTool]:
        """The tools for one instance. Their names start with the integration's ID, such
        as `jira_get_issue`, and the instance's name is added after it. Only call
        get_value when a tool runs: the tools are also created to list them before there
        are any instances."""
        ...


def makes_changes(tool: BaseTool) -> BaseTool:
    """Marks a tool that changes something, so the user can see it before they add an
    instance. Its description also has to say "Only use this if you were asked to."."""
    tool.metadata = {**(tool.metadata or {}), "makes_changes": True}
    return tool


def is_change(tool: BaseTool) -> bool:
    return bool((tool.metadata or {}).get("makes_changes"))
