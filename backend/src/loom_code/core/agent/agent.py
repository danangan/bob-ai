import logging
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from typing import Any

from deepeval.integrations.langchain import CallbackHandler
from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    SummarizationMiddleware,
    TodoListMiddleware,
)
from langchain.chat_models import BaseChatModel, init_chat_model
from langchain.messages import HumanMessage, SystemMessage, ToolCall
from langchain.tools import BaseTool
from langchain_core.globals import set_debug
from langchain_core.messages import BaseMessage
from pydantic import PrivateAttr

from ..security.redaction import redact_log
from ..settings.models import LLMConfig
from ..skills.models import Skill
from ..skills.tool import create_skill_tool
from .context import AgentContext, GitHelperProtocol, SandboxProviderProtocol
from .log import MessageLogger, OnLog
from .middleware import (
    IntegrationErrorMiddleware,
    TaskSummarizationMiddleware,
    create_context_middleware,
)
from .prompts import (
    BASE_PROMPT,
    CHAT_PROMPT,
    CHAT_REPO_PROMPT,
    CHAT_REPOS_PROMPT,
    INTEGRATION_PROMPT,
    RESULTS_PROMPT,
    SKILL_PROMPT,
    TASK_PROMPT,
    TASK_REPO_PROMPT,
    TASK_REPOS_PROMPT,
    TASK_RULES_PROMPT,
    TITLE_PROMPT,
    USER_INSTRUCTIONS_END,
    USER_INSTRUCTIONS_START,
)
from .tools import create_tools

logger = logging.getLogger(__name__)

MAX_STEP_CHARS = 300
TITLE_TIMEOUT_SECONDS = 30


def _describe(tool_call: ToolCall) -> str:
    args = " ".join(
        a for a in redact_log(tool_call["args"]).values() if isinstance(a, str)
    )
    return f"{tool_call['name']} {args}".strip()[:MAX_STEP_CHARS]


def _join_prompts(
    mode: Sequence[str],
    sandbox: str,
    integration_tools: list[BaseTool],
    skills: Sequence[Skill],
    end: Sequence[str] = (),
) -> str:
    """BASE_PROMPT comes first and states its own precedence, so later parts, such as the
    user's own instructions, can't remove it."""
    parts = [BASE_PROMPT, *mode, sandbox]
    if integration_tools:
        names = ", ".join(tool.name for tool in integration_tools)
        parts.append(INTEGRATION_PROMPT.format(tools=names))
    if skills:
        lines = [f"- {skill.name}: {skill.description}" for skill in skills]
        parts.append(SKILL_PROMPT.format(skills="\n".join(lines)))
    parts.extend(end)
    return "\n\n".join(part.strip() for part in parts if part.strip())


class DynamicChatModel(BaseChatModel):
    resolver: Callable[[], str]
    get_llm_config: Callable[[], LLMConfig]
    session_id: str | None = None
    _cache: dict[str, BaseChatModel] = PrivateAttr(default_factory=dict)

    def _build(self, name):
        llm = self.get_llm_config()
        default_headers = None
        if self.session_id is not None and "opencode" in (llm.api_url or "").lower():
            default_headers = {"x-opencode-session": self.session_id}
        return init_chat_model(
            model_provider="openai",
            model=name,
            base_url=llm.api_url,
            api_key=llm.api_key.get_secret_value(),
            default_headers=default_headers,
        )

    def _resolve(self):
        name = self.resolver()
        if name not in self._cache:
            self._cache[name] = self._build(name)
        return self._cache[name]

    def bind_tools(self, tools, **kwargs):
        return self._resolve().bind_tools(tools, **kwargs)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return self._resolve()._generate(
            messages, stop=stop, run_manager=run_manager, **kwargs
        )

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        return self._resolve()._stream(
            messages, stop=stop, run_manager=run_manager, **kwargs
        )

    @property
    def _llm_type(self):
        return "dynamic"


class Agent:
    def __init__(
        self,
        get_llm_config: Callable[[], LLMConfig],
        get_default_model: Callable[[], str],
        context_window: int,
        git_helper: GitHelperProtocol,
        get_sandbox_provider: Callable[[], SandboxProviderProtocol],
        debug_mode: bool = False,
        git_base_url: str = "https://github.com",
        api_base_url: str = "https://api.github.com",
        get_integration_tools: Callable[[], list[BaseTool]] = list,
        get_skills: Callable[[], Sequence[Skill]] = list,
    ):
        set_debug(debug_mode)

        self._get_llm_config = get_llm_config
        self._get_default_model = get_default_model
        self._context_window = context_window
        self._base_urls = {
            "git_base_url": git_base_url,
            "api_base_url": api_base_url,
        }

        self._git_helper = git_helper

        self._get_sandbox_provider = get_sandbox_provider
        self._get_integration_tools = get_integration_tools
        self._get_skills = get_skills

    def _resolver(
        self, model: str | Callable[[], str | None] | None
    ) -> Callable[[], str]:
        """The task's or chat's model, read on each call, or else the LLM server's
        default. Resolved late, since the server may only be reachable when it runs."""
        return lambda: (
            (model() if callable(model) else model) or self._get_default_model()
        )

    def _create_agent(
        self,
        model_name: str | Callable[[], str],
        system_prompt: str,
        integration_tools: list[BaseTool],
        skills: Sequence[Skill],
        has_repo: bool = True,
        summarization: type[SummarizationMiddleware] = TaskSummarizationMiddleware,
        session_id: str | None = None,
    ):
        if callable(model_name):
            model = DynamicChatModel(
                resolver=model_name,
                get_llm_config=self._get_llm_config,
                session_id=session_id,
            )
        else:
            llm = self._get_llm_config()
            default_headers = None
            # It's a hack to only inject this session id to opencode api
            if session_id is not None and "opencode" in (llm.api_url or "").lower():
                default_headers = {"x-opencode-session": session_id}
            model = init_chat_model(
                model_provider="openai",
                model=model_name,
                base_url=llm.api_url,
                api_key=llm.api_key.get_secret_value(),
                default_headers=default_headers,
            )

        middleware: list[AgentMiddleware[Any, Any]] = [
            TodoListMiddleware(),
            *create_context_middleware(model, self._context_window, summarization),
            # Last, so the others also apply to the errors
            IntegrationErrorMiddleware({tool.name for tool in integration_tools}),
        ]

        return create_agent(
            model=model,
            tools=[
                *create_tools(model, self._context_window, has_repo),
                *integration_tools,
                # Half of what one tool can return, see ToolOutputLimitMiddleware
                *(
                    [create_skill_tool(skills, self._context_window // 4)]
                    if skills
                    else []
                ),
            ],
            system_prompt=system_prompt,
            middleware=middleware,
            context_schema=AgentContext,
        )

    def _create_task_prompt(self, custom: str | None, repos: list[str]) -> list[str]:
        if custom is None:
            instructions = TASK_PROMPT
        else:
            # Not formatted, since it can have braces
            instructions = (
                USER_INSTRUCTIONS_START + custom.strip() + USER_INSTRUCTIONS_END
            )
        parts = [instructions, TASK_RULES_PROMPT]
        if len(repos) > 1:
            parts.append(
                TASK_REPOS_PROMPT.format(repos=", ".join(repos), **self._base_urls)
            )
        elif repos:
            parts.append(TASK_REPO_PROMPT.format(repo=repos[0], **self._base_urls))
        return parts

    def start_task(
        self,
        task_id: str,
        instruction: str,
        repo: str | None,
        model: str | Callable[[], str | None] | None = None,
        system_prompt: str | None = None,
        on_log: OnLog = lambda log: None,
        repos: list[str] | None = None,
    ) -> str:
        """`system_prompt` replaces the default task instructions, but not the base
        rules or task rules around them. Calls on_log with the whole system prompt and
        each message as it's added."""
        repos = repos or ([repo] if repo else [])
        # Used for the whole task, even if the settings change
        sandbox_provider = self._get_sandbox_provider()
        integration_tools = self._get_integration_tools()
        skills = self._get_skills()
        full_prompt = _join_prompts(
            self._create_task_prompt(system_prompt, repos),
            sandbox_provider.instructions,
            integration_tools,
            skills,
            end=[RESULTS_PROMPT],
        )
        agent = self._create_agent(
            self._resolver(model),
            full_prompt,
            integration_tools,
            skills,
            has_repo=bool(repos),
            session_id=task_id,
        )
        text = f"Task:\n{instruction}"
        if repos:
            label = "Repository" if len(repos) == 1 else "Repositories"
            text = f"{label}: {', '.join(repos)}\n\n{text}"
        message = HumanMessage(text)
        on_log({"type": "system", "content": full_prompt})
        message_logger = MessageLogger(on_log)
        messages: list[BaseMessage] = [message]
        with self._context(task_id, repo or "", sandbox_provider) as context:
            for state in agent.stream(
                {"messages": messages},
                context=context,
                config={"callbacks": [CallbackHandler()]},
                stream_mode="values",
            ):
                messages = state["messages"]
                message_logger.log(messages)
        return str(messages[-1].text)

    def reply(
        self,
        chat_id: str,
        messages: list[BaseMessage],
        repo: str | None,
        base_branch: str | None,
        model: str | Callable[[], str | None] | None,
        on_step: Callable[[str], None],
        is_stopping: Callable[[], bool] = lambda: False,
        repos: list[str] | None = None,
    ) -> list[BaseMessage]:
        """Returns the messages with the reply added. They may have been summarized.
        Calls on_step with a description of each tool call. Stops at the next step if
        is_stopping becomes true, keeping the work done so far."""
        repos = repos or ([repo] if repo else [])
        sandbox_provider = self._get_sandbox_provider()
        integration_tools = self._get_integration_tools()
        skills = self._get_skills()
        prompt = CHAT_PROMPT
        if len(repos) > 1:
            prompt += CHAT_REPOS_PROMPT.format(
                repos=", ".join(repos), base_branch=base_branch, **self._base_urls
            )
        elif repo:
            prompt += CHAT_REPO_PROMPT.format(
                repo=repo, base_branch=base_branch, **self._base_urls
            )
        agent = self._create_agent(
            self._resolver(model),
            _join_prompts(
                [prompt], sandbox_provider.instructions, integration_tools, skills
            ),
            integration_tools,
            skills,
            has_repo=bool(repos),
            # Unlike a task, a chat's first message isn't always the most important
            summarization=SummarizationMiddleware,
            session_id=chat_id,
        )
        with self._context(
            chat_id, repo or "", sandbox_provider, base_branch
        ) as context:
            for mode, chunk in agent.stream(
                {"messages": messages},
                context=context,
                config={"callbacks": [CallbackHandler()]},
                stream_mode=["updates", "values"],
            ):
                if is_stopping():
                    break
                if mode == "values":
                    messages = chunk["messages"]
                    continue
                for message in (chunk.get("model") or {}).get("messages", []):
                    for tool_call in getattr(message, "tool_calls", []):
                        on_step(_describe(tool_call))
        return messages

    def write_title(self, message: str, reply: str, model: str) -> str:
        """Returns the model's raw answer, which may need cleaning up."""
        llm = self._get_llm_config()
        chat_model = init_chat_model(
            model_provider="openai",
            model=model,
            base_url=llm.api_url,
            api_key=llm.api_key.get_secret_value(),
            timeout=TITLE_TIMEOUT_SECONDS,
            max_retries=0,
        )
        transcript = f"<user>\n{message}\n</user>\n\n<assistant>\n{reply}\n</assistant>"
        answer = chat_model.invoke(
            [SystemMessage(TITLE_PROMPT), HumanMessage(transcript)]
        )
        return str(answer.text)

    @contextmanager
    def _context(
        self,
        id: str,
        repo: str,
        sandbox_provider: SandboxProviderProtocol,
        base_branch: str | None = None,
    ) -> Generator[AgentContext]:
        """Stops the sandbox afterwards, if the agent created it. Tools create it on first
        use, with ensure_sandbox."""
        context = AgentContext(
            id, repo, self._git_helper, sandbox_provider, base_branch
        )
        try:
            yield context
        finally:
            # Waits for a sandbox that's starting, then stops it. A later tool call
            # can't create another.
            with context.sandbox_lock:
                context.closed = True
            if context.sandbox_created:
                try:
                    sandbox_provider.stop(id)
                except Exception:
                    logger.exception("Failed to stop sandbox %s", id)
