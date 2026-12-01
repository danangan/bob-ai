from typing import Protocol

from fastapi import APIRouter, HTTPException, status

from .models import PluginPublic, PluginUpdate
from .plugins.base import PluginStatus
from .plugins.manager import PluginNotReadyError


class PluginManagerProtocol(Protocol):
    def list_plugins(self) -> list[dict]: ...

    def set_status(self, plugin_id: str, status: PluginStatus) -> bool: ...


def create_plugin_router(plugin_manager: PluginManagerProtocol) -> APIRouter:
    router = APIRouter(prefix="/plugins")

    @router.get("", response_model=list[PluginPublic])
    def list_plugins():
        return plugin_manager.list_plugins()

    @router.put("/{plugin_id}", status_code=status.HTTP_204_NO_CONTENT)
    def update_plugin(plugin_id: str, update: PluginUpdate):
        try:
            found = plugin_manager.set_status(plugin_id, update.status)
        except PluginNotReadyError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
        if not found:
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    return router
