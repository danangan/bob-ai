from collections.abc import Callable, Iterable

from langchain.messages import AIMessage, ToolMessage
from langchain_core.messages import BaseMessage

OnLog = Callable[[dict], None]


def _to_log(message: BaseMessage) -> dict:
    if message.additional_kwargs.get("lc_source") == "summarization":
        return {"type": "summary", "content": str(message.text)}

    log: dict = {"type": message.type, "content": str(message.text)}
    if isinstance(message, AIMessage):
        log["reasoning"] = "\n\n".join(
            block.get("reasoning", "")
            for block in message.content_blocks
            if block["type"] == "reasoning"
        )
        log["tool_calls"] = [
            {"id": call["id"], "name": call["name"], "args": call["args"]}
            for call in message.tool_calls
        ] + [
            # args is the text that couldn't be parsed
            {
                "id": call["id"],
                "name": call["name"],
                "args": call["args"],
                "error": call["error"],
            }
            for call in message.invalid_tool_calls
        ]
        if usage := message.usage_metadata:
            log["input_tokens"] = usage["input_tokens"]
            log["output_tokens"] = usage["output_tokens"]
    elif isinstance(message, ToolMessage):
        log["name"] = message.name
        log["tool_call_id"] = message.tool_call_id
        log["failed"] = message.status == "error"
    return log


class MessageLogger:
    """Logs each message once. Summarizing removes messages from the agent's history,
    but the ones it keeps have the same ID."""

    def __init__(self, on_log: OnLog):
        self._on_log = on_log
        self._logged: set[str | None] = set()

    def log(self, messages: Iterable[BaseMessage]):
        for message in messages:
            if message.id not in self._logged:
                self._logged.add(message.id)
                self._on_log(_to_log(message))
