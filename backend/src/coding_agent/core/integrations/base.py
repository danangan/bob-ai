"""What an integration has to provide. See backend/docs/integrations.md."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from langchain.tools import BaseTool

GetVariable = Callable[[str], str]
"""Returns the current value of one of the integration's own variables. Raises IntegrationError
if it isn't set up."""


class IntegrationStatus(StrEnum):
    ENABLED = "enabled"
    DISABLED = "disabled"


class IntegrationError(Exception):
    """The agent and the logs get its message, so it can't include secrets."""


@dataclass(frozen=True)
class IntegrationVariable:
    name: str
    """Starts with the integration's ID, such as JIRA_API_TOKEN for `jira`."""
    description: str
    secret: bool = False


class Integration(Protocol):
    id: str
    """Lowercase, such as `jira`. Don't change it, since the user's settings use it."""
    name: str
    description: str
    """A guide for the user, as Markdown."""
    variables: Sequence[IntegrationVariable]
    """All of them are required."""

    def create_tools(self, get_variable: GetVariable) -> list[BaseTool]:
        """The tools' names start with the integration's ID, such as `jira_get_issue`. Only
        call get_variable when a tool runs: the tools are also created to list them
        before the integration is set up."""
        ...
