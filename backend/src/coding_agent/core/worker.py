import asyncio
import logging
import signal

from bullmq import Job, UnrecoverableError, Worker

from .agent.agent import Agent
from .models import TaskRequest, TaskStatus
from .queue import CODING_TASK_JOB, bullmq_opts
from .task import TaskStore

logger = logging.getLogger(__name__)


def run_task(
    task_id: str, task: TaskRequest, agent: Agent, task_store: TaskStore
) -> str | None:
    # Deleting a task leaves its job in the queue
    if not task_store.update_task(task_id, TaskStatus.RUNNING):
        logger.info("Skipping deleted task %s", task_id)
        return None
    try:
        result = agent.start_task(
            task_id, task.instruction, task.repo, task.base_branch, task.model
        )
    except Exception as e:
        task_store.update_task(task_id, TaskStatus.FAILED, str(e))
        raise
    task_store.update_task(task_id, TaskStatus.SUCCESS, result)
    return result


async def run_worker(queue_name: str, db_url: str, agent: Agent, task_store: TaskStore):
    async def process(job: Job, token: str):
        if job.name != CODING_TASK_JOB:
            raise UnrecoverableError(f"Unknown job: {job.name}")

        task = TaskRequest.model_validate(job.data["task"])
        return run_task(job.data["task_id"], task, agent, task_store)

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    # bullmq types the processor as returning a Future and its options lack `backend`
    worker = Worker(queue_name, process, bullmq_opts(db_url))  # ty: ignore[invalid-argument-type]
    logger.info("Worker listening on queue %s", queue_name)
    await stop.wait()
    await worker.close()
