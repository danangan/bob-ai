from collections.abc import Callable
from typing import Annotated, Protocol

from fastapi import APIRouter, HTTPException, Query, status

from ..api.bulk_delete import BulkDeleteRequest, BulkDeleteResult, bulk_delete
from ..api.errors import check_changed
from .models import RunStatus, TaskRequest, TaskStatus
from .run_store import RunInput


class TaskStoreProtocol(Protocol):
    def create_task(self, task: TaskRequest) -> str: ...

    def get_task(self, task_id: str) -> dict | None: ...

    def list_tasks(
        self,
        limit: int,
        offset: int,
        search: str,
        status: TaskStatus | None,
        scheduled: bool | None,
    ) -> dict: ...

    def retry_task(self, task_id: str) -> bool: ...

    def update_task(self, task_id: str, task: TaskRequest) -> bool: ...

    def cancel_task(self, task_id: str) -> bool: ...

    def delete_task(self, task_id: str) -> bool: ...


class RunStoreProtocol(Protocol):
    def get_run_input(self, run_id: str) -> RunInput | None: ...

    def list_runs(
        self,
        task_id: str,
        limit: int,
        offset: int,
        status: RunStatus | None = None,
        order: str = "desc",
    ) -> dict: ...

    def get_logs(self, run_id: str, after: int) -> list[dict]: ...


def create_task_router(
    task_store: TaskStoreProtocol,
    run_store: RunStoreProtocol,
    get_default_model: Callable[[], str | None],
) -> APIRouter:
    router = APIRouter()

    def with_model(task: TaskRequest) -> TaskRequest:
        # Record the default now so a later config change doesn't affect queued tasks
        if task.model is None:
            return task.model_copy(update={"model": get_default_model()})
        return task

    # A task takes minutes, so a worker runs it and the client polls GET /tasks/{id}
    @router.post("/tasks", status_code=status.HTTP_202_ACCEPTED)
    def create_task(task: TaskRequest):
        return {"id": task_store.create_task(with_model(task))}

    @router.get("/tasks")
    def list_tasks(
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
        search: str = Query("", max_length=200),
        task_status: Annotated[TaskStatus | None, Query(alias="status")] = None,
        scheduled: bool | None = None,
    ):
        return task_store.list_tasks(
            limit, offset, search.strip(), task_status, scheduled
        )

    @router.get("/tasks/{task_id}")
    def get_task(task_id: str):
        task = task_store.get_task(task_id)
        if task is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return task

    # Allowed while running, since a run copies the task when it starts
    @router.patch("/tasks/{task_id}")
    def update_task(task_id: str, task: TaskRequest):
        if not task_store.update_task(task_id, with_model(task)):
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return task_store.get_task(task_id)

    @router.get("/tasks/{task_id}/runs")
    def list_runs(
        task_id: str,
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
        run_status: Annotated[RunStatus | None, Query(alias="status")] = None,
        order: str = Query("desc", pattern="^(asc|desc)$"),
    ):
        if task_store.get_task(task_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return run_store.list_runs(task_id, limit, offset, run_status, order)

    @router.get("/runs/{run_id}/logs")
    def get_run_logs(
        run_id: str,
        after: int = Query(0, ge=0, description="Only return logs after this `seq`"),
    ):
        if run_store.get_run_input(run_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return run_store.get_logs(run_id, after)

    @router.post("/tasks/{task_id}/retry", status_code=status.HTTP_202_ACCEPTED)
    def retry_task(task_id: str):
        check_changed(
            task_store.retry_task(task_id),
            lambda: task_store.get_task(task_id) is not None,
            "Only a finished task can be rerun",
        )

    # The worker stops a running task, so the client polls until it's cancelled
    @router.post("/tasks/{task_id}/cancel", status_code=status.HTTP_202_ACCEPTED)
    def cancel_task(task_id: str):
        check_changed(
            task_store.cancel_task(task_id),
            lambda: task_store.get_task(task_id) is not None,
            "Only a pending or running task can be cancelled",
        )

    @router.post("/tasks/bulk-delete")
    def delete_tasks(request: BulkDeleteRequest) -> BulkDeleteResult:
        return bulk_delete(
            request.ids,
            task_store.delete_task,
            lambda task_id: task_store.get_task(task_id) is not None,
        )

    @router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: str):
        check_changed(
            task_store.delete_task(task_id),
            lambda: task_store.get_task(task_id) is not None,
            "A running task can't be deleted",
        )

    return router
