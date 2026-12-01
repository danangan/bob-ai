from typing import Annotated, Protocol

from fastapi import APIRouter, HTTPException, Path, status

from .models import VariablePublic, VariableUpdate
from .store.variable import Variable

VariableName = Annotated[
    str, Path(pattern=r"^[A-Z][A-Z0-9_]*$", max_length=100, examples=["JIRA_API_TOKEN"])
]


class VariableStoreProtocol(Protocol):
    def list_variables(self) -> list[dict]: ...

    def save(self, name: str, variable: Variable) -> None: ...

    def delete(self, name: str) -> bool: ...


def create_variable_router(variable_store: VariableStoreProtocol) -> APIRouter:
    router = APIRouter(prefix="/variables")

    @router.get("", response_model=list[VariablePublic])
    def list_variables():
        return variable_store.list_variables()

    @router.put("/{name}", status_code=status.HTTP_204_NO_CONTENT)
    def save_variable(name: VariableName, update: VariableUpdate):
        value = update.value.get_secret_value()
        variable_store.save(name, Variable(value, update.secret))

    @router.delete("/{name}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_variable(name: VariableName):
        if not variable_store.delete(name):
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    return router
