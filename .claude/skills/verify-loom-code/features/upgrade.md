# Upgrade a database

After an app update, a user keeps the chats, tasks, runs, logs and schedules from the older version, and gets a backup of the old database.

## Sub-features

- `upgrade-history` keeps finished runs, results and logs.
- `upgrade-status` keeps the status of tasks that never ran or are waiting for a schedule.
- `upgrade-interrupted` marks a running run as failed.
- `upgrade-queue` runs a task that was already in the queue.
- `upgrade-chat` keeps chats.
- `upgrade-integrations` turns an enabled integration (previously called a plugin) into an enabled instance named `Default`. Only `v2` and `v3` have one.
- `upgrade-prompt` keeps tasks' system prompts. Only `v3` has one.
- `upgrade-backup` saves the database from before the upgrade.

## How to get to it (user POV)

- Open the updated app. It upgrades the database as it starts.

## Driving it with verify.mjs

Preconditions:

- A new run started with `up --old-database v0` instead of `up`. It uses [made-up data](../fixtures/) from that version. **Then repeat every step in other runs with `v1`, `v2` and `v3`.** Otherwise, follow the [baseline](./README.md#baseline-preconditions).

Steps:

- **Check the upgrade and backup.** Run `v db "PRAGMA user_version"`, `v db "PRAGMA user_version" backup`, `v db "SELECT id FROM tasks ORDER BY id" backup` and `v db "SELECT COUNT(*) AS without_title FROM tasks WHERE title IS NULL"`. The database has the `VERSION` in `core/tasks/database.py`, and the backup has the old version. Both have all five tasks, none with a title.
- **See old results.** Open the finished task from the history. Run `v click link "Tasks"`, `v open "Old finished job"`, `v wait "Second attempt worked"`, `v wait "First attempt broke"` and `v capture upgrade/history`. Both runs are listed, newest first, with the result and the error already shown.
- **See old logs.** Check which run has the log. Run `v db "SELECT run_id, json_extract(log, '$.content') AS content FROM logs WHERE run_id IN ('old-run-1', 'old-run-2') ORDER BY run_id"` and `v api GET /runs/old-run-2/logs`. Each run still has its own log.
- **See a task that never ran.** Open it. Run `v click link "Tasks"`, `v open "Old unstarted job"`, `v wait "Cancelled"`, `v wait "No runs match"` and `v capture upgrade/never-ran`. It's still cancelled, with no runs.
- **See a schedule.** Open the scheduled task. Run `v click link "Tasks"`, `v open "Old monthly job"`, `v wait "Next run"`, `v wait "No runs match"`, `v capture upgrade/schedule` and `v db "SELECT next_run_at FROM tasks WHERE id = 'old-scheduled'"`. The next run is still in January 2099, in UTC.
- **See interrupted work.** Open the task that was running. Run `v click link "Tasks"`, `v open "Old interrupted job"`, `v wait "The worker stopped before this run finished"` and `v capture upgrade/interrupted`. Its run has failed, and it can be retried.
- **Check the system prompt.** Run `v db "SELECT id, system_prompt FROM tasks WHERE system_prompt IS NOT NULL"`. From `v3`, `old-cancelled` still has `Old system prompt`. From the others, there are none.
- **See queued work.** Open the task that was in the queue. Run `v click link "Tasks"`, `v open "Old queued job"`, `v wait "Stub reply: calculator returned 42" 90` and `v capture upgrade/queued`. It ran successfully.
- **See an old chat.** Open the chat from the history. Run `v click link "Chats"`, `v open "Old chat"`, `v wait "Old answer"` and `v capture upgrade/chat`. Both messages are shown.
- **See the instance.** Run `v click link "General"`, `v click link "Integrations"`, `v wait "Explore"`, `v open "Search, read, create and comment on Jira"`, `v wait "jira_search_issues"`, `v capture upgrade/integration`, `v db "SELECT integration_id, name, status, variables FROM integration_instances"` and `v db "SELECT name FROM sqlite_master WHERE name IN ('plugins', 'integrations')"`. From `v2` and `v3`, there's an enabled `Default` instance that uses `JIRA_BASE_URL`, `JIRA_EMAIL` and `JIRA_API_TOKEN`. It's marked `Not working`, since they aren't saved. From `v0` and `v1`, there are no instances. The old tables are gone.

## Gotchas

- The made-up data has no run that was being cancelled, which would become cancelled, or interrupted chat reply, which would fail. Report those as not verified.
- Don't replace the made-up data with a copy of the user's database, or update the schemas. If the current version changes, keep these fixtures and add one for the version being replaced.
- `v up` saves the stub LLM server's settings after the upgrade, so this doesn't prove that saved settings and secrets are kept.
- `v0` is the last database before versions were numbered. `test_upgrade.py` covers older ones, failed upgrades, simultaneous upgrades and waiting for an older worker.
- Going back to an older version with the backup isn't covered.
- Deleting the VM of `old-run-3` isn't covered, since it never had one.
