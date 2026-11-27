import asyncio
import logging
import signal

from bullmq import Job, UnrecoverableError, Worker

from .agent.agent import Agent
from .models import TaskRequest, TaskStatus
from .queue import CODING_TASK_JOB, bullmq_opts
from .task import TaskStore

logger = logging.getLogger(__name__)


async def run_worker(queue_name: str, db_url: str, agent: Agent, task_store: TaskStore):
    async def process(job: Job, token: str):
        if job.name != CODING_TASK_JOB:
            raise UnrecoverableError(f"Unknown job: {job.name}")

        task_id = job.data["task_id"]
        task = TaskRequest.model_validate(job.data["task"])
        task_store.update_task(task_id, TaskStatus.RUNNING)
        try:
            result = agent.start_task(
                task_id, task.instruction, task.repo, task.base_branch
            )
        except Exception as e:
            task_store.update_task(task_id, TaskStatus.FAILED, str(e))
            raise
        task_store.update_task(task_id, TaskStatus.SUCCESS, result)
        return result

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    # bullmq types the processor as returning a Future and its options lack `backend`
    worker = Worker(queue_name, process, bullmq_opts(db_url))  # ty: ignore[invalid-argument-type]
    logger.info("Worker listening on queue %s", queue_name)
    await stop.wait()
    await worker.close()
