"""What a plugin has to provide. See backend/docs/plugins.md."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from langchain.tools import BaseTool

GetVariable = Callable[[str], str]
"""Returns the current value of one of the plugin's own variables. Raises PluginError
if it isn't set up."""


class PluginStatus(StrEnum):
    ENABLED = "enabled"
    DISABLED = "disabled"


class PluginError(Exception):
    """The agent and the logs get its message, so it can't include secrets."""


@dataclass(frozen=True)
class PluginVariable:
    name: str
    """Starts with the plugin's ID, such as JIRA_API_TOKEN for `jira`."""
    description: str
    secret: bool = False


class Plugin(Protocol):
    id: str
    """Lowercase, such as `jira`. Don't change it, since the user's settings use it."""
    name: str
    description: str
    """A guide for the user, as Markdown."""
    variables: Sequence[PluginVariable]
    """All of them are required."""

    def create_tools(self, get_variable: GetVariable) -> list[BaseTool]:
        """The tools' names start with the plugin's ID, such as `jira_get_issue`. Only
        call get_variable when a tool runs: the tools are also created to list them
        before the plugin is set up."""
        ...
