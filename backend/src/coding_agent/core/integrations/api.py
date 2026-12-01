from typing import Protocol

from fastapi import APIRouter, HTTPException, status

from .manager import InstanceError
from .models import InstanceCreated, InstanceSettings, IntegrationPublic


class IntegrationManagerProtocol(Protocol):
    def list_integrations(self) -> list[dict]: ...

    def create_instance(
        self, integration_id: str, settings: InstanceSettings
    ) -> str | None: ...

    def update_instance(self, instance_id: str, settings: InstanceSettings) -> bool: ...

    def delete_instance(self, instance_id: str) -> bool: ...


def create_integration_router(
    integration_manager: IntegrationManagerProtocol,
) -> APIRouter:
    router = APIRouter()

    @router.get("/integrations", response_model=list[IntegrationPublic])
    def list_integrations():
        return integration_manager.list_integrations()

    @router.post(
        "/integrations/{integration_id}/instances",
        status_code=status.HTTP_201_CREATED,
        response_model=InstanceCreated,
    )
    def create_instance(integration_id: str, settings: InstanceSettings):
        try:
            instance_id = integration_manager.create_instance(integration_id, settings)
        except InstanceError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
        if instance_id is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return {"id": instance_id}

    @router.put(
        "/integration-instances/{instance_id}", status_code=status.HTTP_204_NO_CONTENT
    )
    def update_instance(instance_id: str, settings: InstanceSettings):
        try:
            found = integration_manager.update_instance(instance_id, settings)
        except InstanceError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
        if not found:
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    @router.delete(
        "/integration-instances/{instance_id}", status_code=status.HTTP_204_NO_CONTENT
    )
    def delete_instance(instance_id: str):
        if not integration_manager.delete_instance(instance_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    return router
