import logging
import re
from collections.abc import Sequence
from typing import Protocol

from langchain.tools import BaseTool

from ..encryption import DecryptionError
from ..store.variable import Variable
from .base import GetVariable, Plugin, PluginError, PluginStatus, PluginVariable

logger = logging.getLogger(__name__)


class VariableReader(Protocol):
    def get(self, name: str) -> Variable | None: ...


class PluginStoreProtocol(Protocol):
    def get_status(self, plugin_id: str) -> PluginStatus: ...

    def save_status(self, plugin_id: str, status: PluginStatus) -> None: ...


class PluginNotReadyError(Exception):
    pass


def _check_names(plugin: Plugin):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", plugin.id):
        raise ValueError(f"Invalid plugin ID: {plugin.id!r}")
    for variable in plugin.variables:
        prefix = f"{plugin.id.upper()}_"
        if not re.fullmatch(rf"{prefix}[A-Z0-9_]+", variable.name):
            raise ValueError(f"{variable.name} has to start with {prefix}")


class PluginManager:
    """Gives the agent the tools of the plugins that the user enabled. Each plugin can
    only read the variables it declares."""

    def __init__(
        self,
        plugins: Sequence[Plugin],
        plugin_store: PluginStoreProtocol,
        variables: VariableReader,
    ):
        for plugin in plugins:
            _check_names(plugin)
        self._plugins = {plugin.id: plugin for plugin in plugins}
        if len(self._plugins) != len(plugins):
            raise ValueError("Each plugin needs its own ID")
        self._plugin_store = plugin_store
        self._variables = variables

    def _read(self, variable: PluginVariable) -> str:
        try:
            saved = self._variables.get(variable.name)
        except DecryptionError as e:
            raise PluginError(str(e)) from e
        if saved is None:
            raise PluginError(f"{variable.name} isn't set")
        if variable.secret and not saved.secret:
            raise PluginError(f"{variable.name} has to be saved as a secret")
        return saved.value

    def _problem(self, variable: PluginVariable) -> str | None:
        try:
            self._read(variable)
        except PluginError as e:
            return str(e)
        return None

    def _problems(self, plugin: Plugin) -> list[str]:
        return [p for v in plugin.variables if (p := self._problem(v))]

    def _create_getter(self, plugin: Plugin) -> GetVariable:
        declared = {variable.name: variable for variable in plugin.variables}

        def get_variable(name: str) -> str:
            if name not in declared:
                raise PluginError(f"The {plugin.id} plugin doesn't declare {name}")
            return self._read(declared[name])

        return get_variable

    def _create_plugin_tools(self, plugin: Plugin) -> list[BaseTool]:
        tools = plugin.create_tools(self._create_getter(plugin))
        names = [tool.name for tool in tools]
        if len(set(names)) != len(names) or not all(
            name.startswith(f"{plugin.id}_") for name in names
        ):
            raise ValueError(
                f"Each {plugin.id} tool needs its own name, starting with {plugin.id}_"
            )
        return tools

    def create_tools(self) -> list[BaseTool]:
        """Skips plugins that aren't set up or don't work, so that the agent can still
        work without them."""
        tools = []
        for plugin in self._plugins.values():
            if self._plugin_store.get_status(plugin.id) != PluginStatus.ENABLED:
                continue
            if problems := self._problems(plugin):
                logger.warning("Skipped plugin %s: %s", plugin.id, "; ".join(problems))
                continue
            try:
                tools += self._create_plugin_tools(plugin)
            except Exception:
                logger.exception("Could not create the tools of plugin %s", plugin.id)
        return tools

    def list_plugins(self) -> list[dict]:
        return [self._describe(plugin) for plugin in self._plugins.values()]

    def _describe(self, plugin: Plugin) -> dict:
        return {
            "id": plugin.id,
            "name": plugin.name,
            "description": plugin.description,
            "status": self._plugin_store.get_status(plugin.id),
            "variables": [
                {
                    "name": variable.name,
                    "description": variable.description,
                    "secret": variable.secret,
                    "problem": self._problem(variable),
                }
                for variable in plugin.variables
            ],
            "tools": [
                {"name": tool.name, "description": tool.description}
                for tool in self._create_plugin_tools(plugin)
            ],
        }

    def set_status(self, plugin_id: str, status: PluginStatus) -> bool:
        """Returns False if there's no such plugin. Raises PluginNotReadyError if it
        can't be enabled yet."""
        plugin = self._plugins.get(plugin_id)
        if plugin is None:
            return False
        if status == PluginStatus.ENABLED and (problems := self._problems(plugin)):
            raise PluginNotReadyError("; ".join(problems))
        self._plugin_store.save_status(plugin_id, status)
        return True
