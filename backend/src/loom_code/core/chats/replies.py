"""Runs chat replies in the worker."""

import logging
import re
import time
from collections.abc import Callable

from langchain.messages import AIMessage, HumanMessage
from langchain_core.messages import (
    BaseMessage,
    messages_from_dict,
    messages_to_dict,
)

from ..agent.agent import Agent
from ..security.redaction import redact
from .models import MAX_TITLE_CHARS, ReplyStatus
from .store import ChatStore, PendingReply, default_title

logger = logging.getLogger(__name__)

POLL_SECONDS = 1


def _to_message(message: dict) -> BaseMessage:
    if message["role"] == "user":
        return HumanMessage(message["content"])
    return AIMessage(
        f"[My reply failed: {message['content']}. Anything I did before that, such as "
        "changing files, may still be there.]"
    )


def clean_title(text: str) -> str:
    line = next((line for line in text.splitlines() if line.strip()), "")
    line = re.sub(r"^\s*title\s*:", "", line, flags=re.IGNORECASE)
    line = re.sub(r"[\"“”`*#]", "", line).strip().strip("'‘’").strip()
    return line[:MAX_TITLE_CHARS].strip()


def _write_title(
    reply: PendingReply, content: str, agent: Agent, chat_store: ChatStore
):
    """After the chat's first successful reply, replaces the title from the first message
    with one from the LLM, unless the user renamed the chat."""
    try:
        chat = chat_store.get_chat(reply.chat_id)
        if chat is None:
            return
        successes = [
            m["id"]
            for m in chat["messages"]
            if m["role"] == "assistant" and m["status"] == ReplyStatus.SUCCESS
        ]
        if successes != [reply.id]:
            return
        message = chat["messages"][0]["content"]
        title = clean_title(agent.write_title(message, content, chat["model"]))
        if title:
            chat_store.replace_title(reply.chat_id, default_title(message), title)
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "Couldn't write a title for chat %s: %s",
            reply.chat_id,
            redact(str(e)) or type(e).__name__,
        )


def run_reply(reply: PendingReply, agent: Agent, chat_store: ChatStore):
    try:
        messages = agent.reply(
            reply.chat_id,
            [
                *messages_from_dict(reply.history),
                *(_to_message(message) for message in reply.new_messages),
            ],
            reply.repo,
            reply.base_branch,
            lambda: chat_store.get_chat(reply.chat_id)["model"],
            on_step=lambda step: chat_store.add_step(reply.id, step),
            is_stopping=lambda: chat_store.is_reply_cancelling(reply.id),
            repos=reply.repos,
        )
        # Stopped before the model answered: the last message is still the user's
        last = messages[-1]
        content = str(last.text) if isinstance(last, AIMessage) else ""
        if chat_store.is_reply_cancelling(reply.id):
            chat_store.cancel_running_reply(reply.id, content)
            return
        chat_store.finish_reply(reply, content, messages_to_dict(messages))
    except Exception as e:
        logger.exception("Reply in chat %s failed", reply.chat_id)
        chat_store.fail_reply(reply.id, redact(str(e)) or type(e).__name__)
        return
    _write_title(reply, content, agent, chat_store)


def run_chats(agent: Agent, chat_store: ChatStore, is_stopping: Callable[[], bool]):
    while not is_stopping():
        try:
            if reply := chat_store.claim_reply():
                run_reply(reply, agent, chat_store)
                continue
        except Exception:
            # Otherwise, this thread would stop and chats would never get a reply
            logger.exception("Could not process chats")
        time.sleep(POLL_SECONDS)
