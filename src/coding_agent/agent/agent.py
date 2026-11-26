import logging
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    TodoListMiddleware,
)
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage
from langchain_core.globals import set_debug
from langgraph.store.memory import InMemoryStore

from ..models import TaskStatus
from .context import AgentContext, SandboxProviderProtocol
from .github import GitCredentialHelper
from .tools import create_tools

logger = logging.getLogger(__name__)

TASKS_NAMESPACE = ("tasks",)

SYSTEM_PROMPT = """You are a coding agent that solves a task on a GitHub repository.
1. Create the sandbox with create_sandbox, then clone the repository into it with
   run_github_command (`git clone https://github.com/<repo>.git .`) and check out the base branch.
2. Explore the repository to understand the relevant code.
3. Plan the change with the write_todos tool before editing.
4. Implement the change, keeping it minimal and consistent with the existing style.
5. Run the project's tests or checks if they exist and fix failures you introduced.
6. Create a new branch, commit, and push it with run_github_command.
7. Open a pull request against the base branch with call_github_api
   (POST https://api.github.com/repos/<repo>/pulls).
When done, respond with the pull request URL."""

class Agent:
    def __init__(
        self,
        provider: str,
        model_name: str,
        llm_api_url: str,
        llm_api_key: str,
        gh_app_client_id: str,
        gh_author_name: str,
        gh_author_email: str,
        gh_key_path: str,
        max_model_calls: int,
        sandbox_provider: SandboxProviderProtocol,
        debug_mode: bool = False,
    ):
        set_debug(debug_mode)

        model = init_chat_model(
            model_provider=provider,
            model=model_name,
            base_url=llm_api_url,
            api_key=llm_api_key,
        )
        
        # Holds task records; also exposed to tools/middleware via the agent runtime
        self._store = InMemoryStore()
        self.github_helper = GitCredentialHelper(
            gh_app_client_id,
            gh_key_path,
            gh_author_name,
            gh_author_email,
        )

        self._sandbox_provider = sandbox_provider

        middleware: list[AgentMiddleware[Any, Any]] = [
            TodoListMiddleware(),
            ModelCallLimitMiddleware(run_limit=max_model_calls, exit_behavior="error"),
        ]

        # Shared by all tasks; per-task state (the sandbox) is passed as run context
        self._agent = create_agent(
            model=model,
            tools=create_tools(),
            system_prompt=SYSTEM_PROMPT,
            middleware=middleware,
            context_schema=AgentContext,
            store=self._store,
        )

    def _set_task(self, task_id: str, status: TaskStatus, result: str | None = None):
        self._store.put(TASKS_NAMESPACE, task_id, {"status": status, "result": result})

    def create_task(self, task_id: str):
        self._set_task(task_id, TaskStatus.PENDING)

    def get_task(self, task_id: str) -> dict | None:
        item = self._store.get(TASKS_NAMESPACE, task_id)
        return item.value if item else None

    def start_task(self, task_id: str, instruction: str, repo: str, base_branch: str):
        self._set_task(task_id, TaskStatus.RUNNING)
        message = HumanMessage(
            f"Repository: {repo}\nBase branch: {base_branch}\n\nTask:\n{instruction}"
        )
        try:
            result = self._agent.invoke(
                {"messages": [message]},
                context=AgentContext(
                    task_id, repo, self.github_helper, self.sandbox_provider
                ),
            )
            self._set_task(task_id, TaskStatus.SUCCESS, result["messages"][-1].text)
        except Exception as e:
            logger.exception("Task %s failed", task_id)
            self._set_task(task_id, TaskStatus.FAILED, str(e))
        finally:
            try:
                self.sandbox_provider.stop(task_id)
            except Exception:
                logger.exception("Failed to stop sandbox for task %s", task_id)
