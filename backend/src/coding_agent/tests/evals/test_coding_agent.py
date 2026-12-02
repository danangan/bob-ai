"""End-to-end evals: each golden is a task on a fresh copy of a fixture repo in Gitea.

deepeval test run src/coding_agent/tests/evals/test_coding_agent.py
"""

import uuid

import pytest
from deepeval import assert_test
from deepeval.dataset import ConversationalGolden, EvaluationDataset, Golden
from deepeval.tracing import observe, update_current_trace
from harness import BASE_BRANCH, PullRequestOutcome, inspect_pull_request, seed_repo
from metrics import CODING_AGENT_METRICS, PullRequestCheck
from settings import DATASET_PATH, FIXTURES_DIR

from coding_agent.core.agent.agent import Agent
from coding_agent.tests.utils.test_container import GiteaTestContainer

dataset = EvaluationDataset()
dataset.add_goldens_from_json_file(file_path=str(DATASET_PATH))


@observe(type="agent", name="coding-agent")
def run_task(
    agent: Agent, gitea: GiteaTestContainer, repo: str, instruction: str
) -> PullRequestOutcome:
    try:
        # The metrics grade the pull request, which tasks only open when asked
        final_message = agent.start_task(
            uuid.uuid4().hex,
            f"{instruction}\n\nOpen a pull request with the change.",
            repo,
            BASE_BRANCH,
        )
    except Exception as e:  # noqa: BLE001
        # Score the failure instead of erroring the test.
        final_message = f"Agent failed: {type(e).__name__}: {e}"
    outcome = inspect_pull_request(gitea, repo)
    update_current_trace(input=instruction, output=outcome.render(final_message))
    return outcome


def _fixture(golden: Golden | ConversationalGolden) -> str:
    return (golden.additional_metadata or {})["fixture"]


@pytest.mark.parametrize(
    "golden",
    dataset.goldens,
    ids=[f"{_fixture(g)}-{i}" for i, g in enumerate(dataset.goldens)],
)
def test_coding_agent(golden: Golden, gitea: GiteaTestContainer, agent: Agent):
    fixture = _fixture(golden)
    repo = seed_repo(gitea, FIXTURES_DIR / fixture, f"{fixture}-{uuid.uuid4().hex[:8]}")
    outcome = run_task(agent, gitea, repo, golden.input)
    assert_test(
        golden=golden, metrics=[*CODING_AGENT_METRICS, PullRequestCheck(outcome)]
    )
