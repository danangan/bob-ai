from collections.abc import Callable
from typing import Protocol

from fastapi import APIRouter, HTTPException, Query, status

from ..api.bulk_delete import BulkDeleteRequest, BulkDeleteResult, bulk_delete
from ..api.errors import check_changed
from .models import ChatMessageRequest, ChatRequest, ChatTitleRequest
from .store import ChatBusyError


class ChatStoreProtocol(Protocol):
    def create_chat(self, request: ChatRequest, model: str) -> str: ...

    def send_message(self, chat_id: str, message: str) -> bool: ...

    def list_chats(
        self, limit: int, offset: int, search: str, has_repo: bool | None
    ) -> dict: ...

    def get_chat(self, chat_id: str) -> dict | None: ...

    def update_model(self, chat_id: str, model: str) -> bool: ...

    def rename_chat(self, chat_id: str, title: str) -> bool: ...

    def cancel_reply(self, chat_id: str) -> bool: ...

    def delete_chat(self, chat_id: str) -> bool: ...


def create_chat_router(
    chat_store: ChatStoreProtocol, get_default_model: Callable[[], str]
) -> APIRouter:
    router = APIRouter(prefix="/chats")

    # Like tasks, a worker writes the reply and the client polls GET /chats/{id}
    @router.post("", status_code=status.HTTP_202_ACCEPTED)
    def create_chat(request: ChatRequest):
        model = request.model or get_default_model()
        return {"id": chat_store.create_chat(request, model)}

    @router.get("")
    def list_chats(
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
        search: str = Query("", max_length=200),
        has_repo: bool | None = None,
    ):
        return chat_store.list_chats(limit, offset, search.strip(), has_repo)

    @router.get("/{chat_id}")
    def get_chat(chat_id: str):
        chat = chat_store.get_chat(chat_id)
        if chat is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return chat

    @router.patch("/{chat_id}/model")
    def update_chat_model(chat_id: str, model: str):
        check_changed(
            chat_store.update_model(chat_id, model),
            lambda: chat_store.get_chat(chat_id) is not None,
            "Chat not found",
        )
        return chat_store.get_chat(chat_id)

    @router.patch("/{chat_id}/title")
    def rename_chat(chat_id: str, request: ChatTitleRequest):
        if not chat_store.rename_chat(chat_id, request.title):
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return chat_store.get_chat(chat_id)

    @router.post("/{chat_id}/messages", status_code=status.HTTP_202_ACCEPTED)
    def send_message(chat_id: str, request: ChatMessageRequest):
        try:
            found = chat_store.send_message(chat_id, request.message)
        except ChatBusyError as e:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Wait for the current reply to finish"
            ) from e
        if not found:
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    @router.post("/{chat_id}/cancel", status_code=status.HTTP_202_ACCEPTED)
    def cancel_reply(chat_id: str):
        check_changed(
            chat_store.cancel_reply(chat_id),
            lambda: chat_store.get_chat(chat_id) is not None,
            "There's no reply to cancel",
        )

    @router.post("/bulk-delete")
    def delete_chats(request: BulkDeleteRequest) -> BulkDeleteResult:
        return bulk_delete(
            request.ids,
            chat_store.delete_chat,
            lambda chat_id: chat_store.get_chat(chat_id) is not None,
        )

    @router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_chat(chat_id: str):
        check_changed(
            chat_store.delete_chat(chat_id),
            lambda: chat_store.get_chat(chat_id) is not None,
            "A chat can't be deleted during a reply",
        )

    return router
