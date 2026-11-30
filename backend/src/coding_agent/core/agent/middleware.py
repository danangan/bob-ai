import json
from collections.abc import Callable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, SummarizationMiddleware
from langchain.chat_models import BaseChatModel
from langchain.messages import AIMessage, ToolMessage
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.types import Command


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    head = max_chars // 2
    tail = max_chars - head
    return (
        f"{text[:head]}\n\n"
        f"[{len(text) - max_chars} characters omitted. Narrow the command or request "
        "to see them, e.g. with grep, head, sed -n, or pagination.]\n\n"
        f"{text[len(text) - tail :]}"
    )


class ToolOutputLimitMiddleware(AgentMiddleware[Any, Any]):
    """Caps the combined output of the tool calls made in one model turn."""

    def __init__(self, max_chars: int):
        super().__init__()
        self._max_chars = max_chars

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        result = handler(request)
        if not isinstance(result, ToolMessage):
            return result

        last_message = request.state["messages"][-1]
        calls = (
            len(last_message.tool_calls) if isinstance(last_message, AIMessage) else 1
        )
        max_chars = self._max_chars // max(calls, 1)

        # GitHub responses such as directory listings can pass for content blocks.
        content = (
            result.content
            if isinstance(result.content, str)
            else json.dumps(result.content, ensure_ascii=False)
        )
        if len(content) <= max_chars:
            return result
        return result.model_copy(update={"content": _truncate(content, max_chars)})


class TaskSummarizationMiddleware(SummarizationMiddleware):
    """Summarizes old messages but keeps the first one, the task, verbatim."""

    def before_model(self, state, runtime):
        update = super().before_model(state, runtime)
        if update:
            # Index 0 is the RemoveMessage that clears the history.
            update["messages"].insert(1, state["messages"][0])
        return update


def create_context_middleware(
    model: BaseChatModel, context_window: int
) -> list[AgentMiddleware[Any, Any]]:
    return [
        # A quarter of the window at 2 chars/token, since code and logs tokenize poorly.
        ToolOutputLimitMiddleware(max_chars=context_window // 2),
        TaskSummarizationMiddleware(
            model=model,
            # The other half is for new tool output, the response, and the prompt and
            # tool schemas, which the trigger's estimate may not include.
            trigger=("tokens", context_window // 2),
            keep=("tokens", context_window // 4),
            # The default only summarizes the last 4,000 tokens of the old messages.
            trim_tokens_to_summarize=None,
        ),
    ]
