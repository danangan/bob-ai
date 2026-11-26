import uuid

from fastapi import BackgroundTasks, FastAPI, HTTPException, status

from .agent.agent import Agent
from .models import TaskRequest


def create_api_server(agent: Agent) -> FastAPI:
    app = FastAPI()

    @app.get("/healthz")
    def healthz():
        return {"status": "success"}

    # A task takes minutes, so it runs in the background and the client polls GET /tasks/{id}
    @app.post("/tasks", status_code=status.HTTP_202_ACCEPTED)
    def create_task(request: TaskRequest, background_tasks: BackgroundTasks):
        task_id = uuid.uuid4().hex
        agent.create_task(task_id)
        background_tasks.add_task(
            agent.start_task,
            task_id,
            request.instruction,
            request.repo,
            request.base_branch,
        )
        return {"id": task_id}

    @app.get("/tasks/{task_id}")
    def get_task(task_id: str):
        task = agent.get_task(task_id)
        if task is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return task

    return app
