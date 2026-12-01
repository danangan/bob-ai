# Manage tasks

A user can follow a task's progress, read its result and logs, see its schedule, and cancel, retry or delete it.

## Sub-features

- `task-result` shows a successful run's result.
- `task-activity` shows the latest action of a run that hasn't ended, how long it's been running, and its last update.
- `task-status` shows each status with its own icon in the sidebar, which changes as soon as the task's page does.
- `task-logs` shows what the agent did, and can expand or collapse all of it.
- `task-results` shows the result or error of each run on the page, without choosing it.
- `task-fail` shows why a run failed.
- `task-cancel` stops a run after confirmation.
- `task-cancel-pending` takes a task out of the queue. It goes back to its latest run's status, or is cancelled if it never ran.
- `task-retry` puts a failed or cancelled task back in the queue.
- `task-schedule` shows a task's schedule and next run.
- `task-delete-failed` shows why a task couldn't be deleted. The confirmation can't be closed before then.
- `task-delete` deletes a task, its runs and its logs after confirmation. It can't be deleted while it's running.

## How to get to it (user POV)

- Choose `History`, `Task` in the sidebar, then a task.
- Choose a task under `Recent tasks` in the sidebar.
- [Create a task](./create-task.md), which opens its page.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- Tasks are created with the app's API, because they have a repository, and [choosing one needs GitHub](./create-task.md). Each `POST` must return status 202.

Steps:

- **Set up a successful task.** Run `v api POST /tasks '{"instruction":"Sum job [calc]","repo":"verify/example"}'`. The status is 202.
- **See the result.** Open the task from the history. Run `v click link "Task"`, `v open "Sum job [calc]"`, `v wait "Stub reply: calculator returned 42" 90` and `v capture manage-tasks/result`. The run was successful and its result is shown.
- **Read the logs.** Choose `Logs`. Run `v click button "Logs"`, `v wait "Tool result"`, `v capture manage-tasks/logs` and `v db "SELECT r.status, COUNT(*) AS logs FROM runs r JOIN logs l ON l.run_id = r.id GROUP BY r.id"`. The calculator call and its result are listed. The database has one successful run with five logs.
- **Expand and collapse the logs.** Run `v click button "Collapse all"`, `v gone "6*7"`, `v capture manage-tasks/logs-collapsed`, `v click button "Expand all"`, `v wait "You are a coding agent"`, `v wait "6*7"`, `v capture manage-tasks/logs-expanded`, `v click button "Collapse all"` and `v gone "You are a coding agent"`. Every entry closes, opens, including the system prompt, and closes again.
- **Open it from recent tasks.** Open another page, then the recent task. Run `v click link "New task"`, `v click link "Success Sum job [calc]"` and `v wait "Stub reply: calculator returned 42"`. The same task opens.
- **Delete it.** Choose `Delete`, then confirm. Run `v click button "Delete"`, `v wait "Delete this task?"`, `v capture manage-tasks/delete-confirm`, `v click button "Delete"` and `v wait "By default, the agent works on the repo and opens a pull request."`. The new task page opens.
- **Check it was deleted.** Open the history. Run `v click link "Task"`, `v wait "No tasks yet."`, `v capture manage-tasks/deleted` and `v db "SELECT (SELECT COUNT(*) FROM tasks) AS tasks, (SELECT COUNT(*) FROM runs) AS runs, (SELECT COUNT(*) FROM logs) AS logs"`. The history is empty and all counts are 0.
- **See a schedule.** Create a scheduled task, then open it. Run `v api POST /tasks '{"instruction":"Monthly job","repo":"verify/example","schedule":"0 9 15 * *","timezone":"UTC"}'`, `v click link "Task"`, `v open "Monthly job"`, `v wait "Next run"` and `v capture manage-tasks/schedule`. The page shows the schedule, its time zone and the next run.
- **See a failure.** Create a task that fails, then open it. Run `v api POST /tasks '{"instruction":"Broken job [fail]","repo":"verify/example"}'`, `v click link "Task"`, `v open "Broken job [fail]"`, `v wait "Stub LLM failure" 90`, `v wait "Retry"` and `v capture manage-tasks/failed`. The error and `Retry` are shown.
- **See two runs.** Retry it, and wait for the second run. Run `v click button "Retry"`, `v gone "Retry"`, `v wait "Retry" 90`, `v capture manage-tasks/two-runs` and `v db "SELECT r.status, r.result FROM tasks t JOIN runs r ON r.task_id = t.id WHERE t.instruction = 'Broken job [fail]'"`. Both runs failed, and both errors are shown.
- **Press Escape while deleting.** Run `v api POST /tasks '{"instruction":"Not deleted","repo":"verify/example","schedule":"0 9 15 * *"}'`, `v click link "Task"`, `v open "Not deleted"`, `v click button "Delete"`, `v wait "Delete this task?"`, `v fail DELETE "/tasks/$(v db "SELECT id FROM tasks WHERE instruction = 'Not deleted'" | grep -oE '[0-9a-f]{8}-[0-9a-f-]+')" 3`, `v click button "Delete"`, `v wait "Deleting…"`, `v press Escape`, `v wait "Stub API failure" 10`, `v capture manage-tasks/delete-failed`, `v press Escape` and `v gone "Delete this task?"`. Escape doesn't close it until the delete has finished, so the error is shown.
- **Start a long task.** Create it, then wait for its run. Run `v api POST /tasks '{"instruction":"Long job [slow]","repo":"verify/example"}'`, `v click link "Task"`, `v open "Long job [slow]"`, `v wait "In progress" 90`, `v wait "Waiting for the model's first response"`, `v wait "Running for"`, `v wait "Last update"`, `v snapshot`, `v capture manage-tasks/running`, `v click button "Activity"`, `v gone "Running for"`, `v click button "Activity"` and `v wait "Running for"`. It's in progress, and `Delete` is disabled. `Activity` is open, and can be closed. In the sidebar, its icon is `In progress`, and the failed and scheduled tasks have different ones.
- **Cancel before the first run.** While the long task runs, create another, open it and cancel it. Run `v api POST /tasks '{"instruction":"Unstarted job","repo":"verify/example"}'`, `v click link "Task"`, `v open "Unstarted job"`, `v wait "Pending"`, `v click button "Cancel"`, `v wait "Cancel this run?"`, `v click button "Cancel run"`, `v wait "Cancelled"`, `v wait "No runs yet"`, `v capture manage-tasks/cancelled-pending` and `v db "SELECT queued, (SELECT COUNT(*) FROM runs r WHERE r.task_id = t.id) AS runs FROM tasks t WHERE instruction = 'Unstarted job'"`. It's cancelled, and both values are 0.
- **Cancel a queued retry.** Retry the failed task, then cancel it. Run `v click link "Task"`, `v open "Broken job [fail]"`, `v click button "Retry"`, `v wait "Pending"`, `v capture manage-tasks/retry-pending`, `v click button "Cancel"`, `v wait "Cancel this run?"`, `v click button "Cancel run"`, `v gone "Pending"`, `v wait "Retry"`, `v capture manage-tasks/retry-cancelled` and `v db "SELECT t.queued, r.status FROM tasks t JOIN runs r ON r.task_id = t.id WHERE t.instruction = 'Broken job [fail]'"`. The task is `Failed` again, not `Cancelled`. It still has two runs, each with `queued` 0 and status `failed`.
- **Return to the long task.** Open it. Run `v click link "Task"`, `v open "Long job [slow]"` and `v wait "In progress"`. It's still in progress.
- **Cancel it.** Choose `Cancel`, then confirm. Run `v click button "Cancel"`, `v wait "Cancel this run?"`, `v capture manage-tasks/cancel-confirm`, `v click button "Cancel run"`, `v wait "Cancelled" 30`, `v gone "Running for"`, `v capture manage-tasks/cancelled` and `v db "SELECT t.queued, r.status, r.finished_at IS NOT NULL AS finished FROM tasks t JOIN runs r ON r.task_id = t.id WHERE t.instruction = 'Long job [slow]'"`. The page shows `Cancelled`. The database has `queued` 0, status `cancelled` and `finished` 1.
- **Retry it.** Choose `Retry`. Run `v click button "Retry"`, `v gone "Retry"`, `v capture manage-tasks/retried` and `v api GET /tasks`. The button disappears, and the API shows `Long job [slow]` as `pending` or `running`.

## Gotchas

- An idle worker can take up to 60 seconds to find a task. After finishing a run, it immediately looks for another.
- Runs happen one at a time. A retried task keeps its original place in the queue, so run the `[slow]` steps last.
- The stub's `[slow]` reply takes 2 minutes. Finish the steps from starting the long task to cancelling it before then.
- The UI shows a `running` task as `In progress`.
- In the sidebar, a task link's name starts with its status, such as `Success Sum job [calc]`. In the history, it also has the repository and time, so use `v open`.
- `v api` exits with 0 even for an error response. Check `status`.
- `v db` uses the current table names. After a data model change, run `v db "SELECT sql FROM sqlite_master"`.
- This doesn't cover a scheduled run starting by itself, cancelling a scheduled task's run (its schedule continues), more than 10 runs, Git, pull requests or VMs. Cancelling doesn't prove that a VM is deleted.
