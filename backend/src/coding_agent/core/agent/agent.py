import logging
from typing import Any

from deepeval.integrations.langchain import CallbackHandler
from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    TodoListMiddleware,
)
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage
from langchain_core.globals import set_debug

from .context import AgentContext, GitHelperProtocol, SandboxProviderProtocol
from .middleware import create_context_middleware
from .tools import create_tools

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a coding agent that solves a task on a git repository.
1. Create the sandbox with create_sandbox, then clone the repository into it with
   run_github_command (`git clone {git_base_url}/<repo>.git .`) and check out the base branch.
2. Explore the repository to understand the relevant code.
3. Plan the change with the write_todos tool before editing.
4. Implement the change, keeping it minimal and consistent with the existing style.
5. Run the project's tests or checks if they exist and fix failures you introduced.
6. Create a new branch, commit, and push it with run_github_command.
7. Open a pull request against the base branch with call_github_api
   (POST {api_base_url}/repos/<repo>/pulls).
When done, respond with the pull request URL."""


class Agent:
    def __init__(
        self,
        provider: str,
        model_name: str,
        llm_api_url: str,
        llm_api_key: str,
        max_model_calls: int,
        context_window: int,
        git_helper: GitHelperProtocol,
        sandbox_provider: SandboxProviderProtocol,
        debug_mode: bool = False,
        git_base_url: str = "https://github.com",
        api_base_url: str = "https://api.github.com",
    ):
        set_debug(debug_mode)

        model = init_chat_model(
            model_provider=provider,
            model=model_name,
            base_url=llm_api_url,
            api_key=llm_api_key,
        )

        self._git_helper = git_helper

        self._sandbox_provider = sandbox_provider

        middleware: list[AgentMiddleware[Any, Any]] = [
            TodoListMiddleware(),
            *create_context_middleware(model, context_window),
            ModelCallLimitMiddleware(run_limit=max_model_calls, exit_behavior="error"),
        ]

        self._agent = create_agent(
            model=model,
            tools=create_tools(),
            system_prompt=SYSTEM_PROMPT.format(
                git_base_url=git_base_url, api_base_url=api_base_url
            ),
            middleware=middleware,
            context_schema=AgentContext,
        )

    def start_task(
        self, task_id: str, instruction: str, repo: str, base_branch: str
    ) -> str:
        message = HumanMessage(
            f"Repository: {repo}\nBase branch: {base_branch}\n\nTask:\n{instruction}"
        )
        try:
            result = self._agent.invoke(
                {"messages": [message]},
                context=AgentContext(
                    task_id, repo, self._git_helper, self._sandbox_provider
                ),
                config={"callbacks": [CallbackHandler()]},
            )
            return str(result["messages"][-1].text)
        finally:
            try:
                self._sandbox_provider.stop(task_id)
            except Exception:
                logger.exception("Failed to stop sandbox for task %s", task_id)
