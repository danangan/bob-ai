import logging
import re
from collections.abc import Sequence
from typing import Protocol

from langchain.tools import BaseTool

from ..security.encryption import DecryptionError
from ..variables.store import Variable
from .base import (
    GetVariable,
    Integration,
    IntegrationError,
    IntegrationStatus,
    IntegrationVariable,
)

logger = logging.getLogger(__name__)


class VariableReader(Protocol):
    def get(self, name: str) -> Variable | None: ...


class IntegrationStoreProtocol(Protocol):
    def get_status(self, integration_id: str) -> IntegrationStatus: ...

    def save_status(self, integration_id: str, status: IntegrationStatus) -> None: ...


class IntegrationNotReadyError(Exception):
    pass


def _check_names(integration: Integration):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", integration.id):
        raise ValueError(f"Invalid integration ID: {integration.id!r}")
    for variable in integration.variables:
        prefix = f"{integration.id.upper()}_"
        if not re.fullmatch(rf"{prefix}[A-Z0-9_]+", variable.name):
            raise ValueError(f"{variable.name} has to start with {prefix}")


class IntegrationManager:
    """Gives the agent the tools of the integrations that the user enabled. Each integration can
    only read the variables it declares."""

    def __init__(
        self,
        integrations: Sequence[Integration],
        integration_store: IntegrationStoreProtocol,
        variables: VariableReader,
    ):
        for integration in integrations:
            _check_names(integration)
        self._integrations = {
            integration.id: integration for integration in integrations
        }
        if len(self._integrations) != len(integrations):
            raise ValueError("Each integration needs its own ID")
        self._integration_store = integration_store
        self._variables = variables

    def _read(self, variable: IntegrationVariable) -> str:
        try:
            saved = self._variables.get(variable.name)
        except DecryptionError as e:
            raise IntegrationError(str(e)) from e
        if saved is None:
            raise IntegrationError(f"{variable.name} isn't set")
        if variable.secret and not saved.secret:
            raise IntegrationError(f"{variable.name} has to be saved as a secret")
        return saved.value

    def _problem(self, variable: IntegrationVariable) -> str | None:
        try:
            self._read(variable)
        except IntegrationError as e:
            return str(e)
        return None

    def _problems(self, integration: Integration) -> list[str]:
        return [p for v in integration.variables if (p := self._problem(v))]

    def _create_getter(self, integration: Integration) -> GetVariable:
        declared = {variable.name: variable for variable in integration.variables}

        def get_variable(name: str) -> str:
            if name not in declared:
                raise IntegrationError(
                    f"The {integration.id} integration doesn't declare {name}"
                )
            return self._read(declared[name])

        return get_variable

    def _create_integration_tools(self, integration: Integration) -> list[BaseTool]:
        tools = integration.create_tools(self._create_getter(integration))
        names = [tool.name for tool in tools]
        if len(set(names)) != len(names) or not all(
            name.startswith(f"{integration.id}_") for name in names
        ):
            raise ValueError(
                f"Each {integration.id} tool needs its own name, starting with {integration.id}_"
            )
        return tools

    def create_tools(self) -> list[BaseTool]:
        """Skips integrations that aren't set up or don't work, so that the agent can still
        work without them."""
        tools = []
        for integration in self._integrations.values():
            if (
                self._integration_store.get_status(integration.id)
                != IntegrationStatus.ENABLED
            ):
                continue
            if problems := self._problems(integration):
                logger.warning(
                    "Skipped integration %s: %s", integration.id, "; ".join(problems)
                )
                continue
            try:
                tools += self._create_integration_tools(integration)
            except Exception:
                logger.exception(
                    "Could not create the tools of integration %s", integration.id
                )
        return tools

    def list_integrations(self) -> list[dict]:
        return [
            self._describe(integration) for integration in self._integrations.values()
        ]

    def _describe(self, integration: Integration) -> dict:
        return {
            "id": integration.id,
            "name": integration.name,
            "description": integration.description,
            "status": self._integration_store.get_status(integration.id),
            "variables": [
                {
                    "name": variable.name,
                    "description": variable.description,
                    "secret": variable.secret,
                    "problem": self._problem(variable),
                }
                for variable in integration.variables
            ],
            "tools": [
                {"name": tool.name, "description": tool.description}
                for tool in self._create_integration_tools(integration)
            ],
        }

    def set_status(self, integration_id: str, status: IntegrationStatus) -> bool:
        """Returns False if there's no such integration. Raises IntegrationNotReadyError if it
        can't be enabled yet."""
        integration = self._integrations.get(integration_id)
        if integration is None:
            return False
        if status == IntegrationStatus.ENABLED and (
            problems := self._problems(integration)
        ):
            raise IntegrationNotReadyError("; ".join(problems))
        self._integration_store.save_status(integration_id, status)
        return True
