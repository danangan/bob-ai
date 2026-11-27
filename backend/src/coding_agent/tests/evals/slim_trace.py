"""Trace metrics send the whole trace to the judge. LangGraph spans (graph,
middleware, node) and LLM span inputs each replay the conversation so far,
file contents included, so a coding agent's trace grows quadratically and blows
past the judge's context and rate limits (~1M chars for one 13-call run)."""

import json
import os
import uuid
from pathlib import Path
from typing import Any

from deepeval.metrics import StepEfficiencyMetric, TaskCompletionMetric
from deepeval.test_case import LLMTestCase

MAX_SPAN_CHARS = 2000
_KEPT_KEYS = ("name", "type", "input", "output", "error", "tools_called")


def _truncate(value: Any) -> Any:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    if len(text) <= MAX_SPAN_CHARS:
        return value
    return f"{text[:MAX_SPAN_CHARS]}… [{len(text) - MAX_SPAN_CHARS} chars truncated]"


def _slim_children(span: dict) -> list[dict]:
    children = []
    for child in span.get("children") or []:
        if "Middleware" in str(child.get("name")):
            children.extend(_slim_children(child))
        else:
            children.append(_slim_span(child))
    return children


def _slim_span(span: dict) -> dict:
    """Keeps what the agent decided (LLM outputs) and did (tool I/O)."""
    span_type = str(span.get("type", "")).lower()
    out = {k: span[k] for k in _KEPT_KEYS if span.get(k) not in (None, "", [])}
    if not span_type.endswith("tool"):
        out.pop("input", None)
    if not span_type.endswith(("tool", "llm")):
        out.pop("output", None)
    if not span_type.endswith("llm"):
        out.pop("tools_called", None)
    for key in ("input", "output"):
        if key in out:
            out[key] = _truncate(out[key])
    out["children"] = _slim_children(span)
    return out


def slim(trace: dict) -> dict:
    """The root span (task + PR diff) is kept whole."""
    out = {k: trace[k] for k in _KEPT_KEYS if trace.get(k) not in (None, "", [])}
    out.pop("tools_called", None)
    out["children"] = _slim_children(trace)
    return out


def _slim_test_case(test_case: LLMTestCase) -> None:
    trace = test_case._trace_dict
    if not isinstance(trace, dict) or trace.get("_slim"):
        return
    slimmed = {**slim(trace), "_slim": True}
    test_case._trace_dict = slimmed
    if trace_dir := os.environ.get("EVAL_TRACE_DIR"):
        path = Path(trace_dir) / f"{uuid.uuid4().hex[:8]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(slimmed, indent=2, default=str))


class _SlimTraceMixin:
    _template_class: str
    """Prompt templates are looked up by class name; reuse the parent's."""

    def _get_prompt(self, method, *, template_class=None, **kwargs) -> str:
        return super()._get_prompt(  # ty: ignore[missing-attribute]
            method, template_class=template_class or self._template_class, **kwargs
        )

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        _slim_test_case(test_case)
        return super().measure(test_case, *args, **kwargs)  # ty: ignore[missing-attribute]

    async def a_measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        _slim_test_case(test_case)
        return await super().a_measure(test_case, *args, **kwargs)  # ty: ignore[missing-attribute]


class SlimTraceTaskCompletionMetric(_SlimTraceMixin, TaskCompletionMetric):
    _template_class = "TaskCompletionMetric"


class SlimTraceStepEfficiencyMetric(_SlimTraceMixin, StepEfficiencyMetric):
    _template_class = "StepEfficiencyMetric"
