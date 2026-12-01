from typing import Protocol

from fastapi import APIRouter, HTTPException, status

from .integrations.base import IntegrationStatus
from .integrations.manager import IntegrationNotReadyError
from .models import IntegrationPublic, IntegrationUpdate


class IntegrationManagerProtocol(Protocol):
    def list_integrations(self) -> list[dict]: ...

    def set_status(self, integration_id: str, status: IntegrationStatus) -> bool: ...


def create_integration_router(
    integration_manager: IntegrationManagerProtocol,
) -> APIRouter:
    router = APIRouter(prefix="/integrations")

    @router.get("", response_model=list[IntegrationPublic])
    def list_integrations():
        return integration_manager.list_integrations()

    @router.put("/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
    def update_integration(integration_id: str, update: IntegrationUpdate):
        try:
            found = integration_manager.set_status(integration_id, update.status)
        except IntegrationNotReadyError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
        if not found:
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    return router
