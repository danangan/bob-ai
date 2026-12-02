"""Runs chat replies in the worker."""

import logging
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
from .store import ChatStore, PendingReply

logger = logging.getLogger(__name__)

POLL_SECONDS = 1


def _to_message(message: dict) -> BaseMessage:
    if message["role"] == "user":
        return HumanMessage(message["content"])
    return AIMessage(
        f"[My reply failed: {message['content']}. Anything I did before that, such as "
        "changing files, may still be there.]"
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
        if chat_store.is_reply_cancelling(reply.id):
            chat_store.cancel_running_reply(reply.id, str(messages[-1].text))
        else:
            chat_store.finish_reply(
                reply, str(messages[-1].text), messages_to_dict(messages)
            )
    except Exception as e:
        logger.exception("Reply in chat %s failed", reply.chat_id)
        chat_store.fail_reply(reply.id, redact(str(e)) or type(e).__name__)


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
