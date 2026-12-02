# Create a task

A user can give the agent one-time or scheduled work, with an optional timeout under `Advanced`. The agent works out what the task needs: an answer, a review, a plan or a change, which it pushes to an `agent/` branch. Repositories are optional, and a system prompt can replace the default instructions. **In this setup, tasks with a repository can't be created in the form, since they need GitHub.**

## Sub-features

- `task-general` creates a task with a system prompt and no repository.
- `task-advanced` hides the system prompt until `Advanced` is opened.
- `task-blank` needs an instruction that isn't blank.
- `task-title` gives the task an optional title.
- `task-model` uses the chosen model.
- `task-create-scheduled` creates an hourly, daily, weekly or monthly task.
- `task-repository` chooses a GitHub repository.

## How to get to it (user POV)

- Choose `New task` in the sidebar. It's also the first page when the app opens, and the page shown after deleting a task.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- For `task-repository`, a connected GitHub App with access to a repository. **This isn't available.**

Steps:

- **Open the form.** Run `v click link "New task"`, `v wait "verify-model (default)"`, `v wait "Connect GitHub to choose repositories"` and `v capture create-task/start`. `Advanced` is closed, and `Create task` is disabled.
- **Enter the task.** Choose another model too. Run `v click combobox "Model"`, `v click option "verify-model-2"`, `v fill "Title (optional)" "Haiku"` and `v fill "Instruction" "Write one [calc]"`. `Create task` is still disabled, because there's no repository.
- **Enter a system prompt.** Open `Advanced`. Run `v click-text "Advanced"`, `v fill "System prompt (optional)" "You write haikus. Keep {braces} as they are."`, `v wait "Repository (optional)"` and `v capture create-task/advanced`. The repository is now optional, and `Create task` is enabled.
- **Create it.** Run `v click button "Create task"`, `v wait "Haiku"`, `v wait "Stub reply: calculator returned 42" 90`, `v click-text "System prompt"`, `v wait "Keep {braces} as they are."` and `v capture create-task/created`. Its page opens, with the title, system prompt and result, but no repository.
- **Check what was saved and sent.** Run `v db "SELECT title, system_prompt, repo FROM tasks"`, `v db "SELECT json_extract(log, '$.content') LIKE 'You write haikus. Keep {braces} as they are.%' AS starts_with_it, json_extract(log, '$.content') LIKE '%pull request%' AS mentions_prs FROM logs WHERE json_extract(log, '$.type') = 'system'"` and `v logs llm`. `repo` is `null`. `starts_with_it` is 1 and `mentions_prs` is 0. Both `calc` requests used `verify-model-2`, without `run_github_command` or `call_github_api`.
- **Create a scheduled one.** Run `v click link "New task"`, `v wait "verify-model (default)"`, `v fill "Instruction" "Scheduled haiku"`, `v click-text "Advanced"`, `v fill "System prompt (optional)" "Be brief"`, `v click button "Scheduled"`, `v wait "Every day at 09:00"`, `v click button "Create task"`, `v wait "Next run"`, `v capture create-task/scheduled` and `v db "SELECT schedule FROM tasks WHERE schedule IS NOT NULL"`. It has no runs yet, and its schedule is `0 9 * * *`.
- **Choose a model and other schedules.** Run `v click link "New task"`, `v wait "verify-model (default)"`, `v click combobox "Model"`, `v click option "verify-model-2"`, `v fill "Instruction" "Weekly haiku"`, `v click-text "Advanced"`, `v fill "System prompt (optional)" "Be brief"`, `v click button "Scheduled"`, `v click button "Hourly"`, `v select "Minutes past the hour" ":15"`, `v wait "Every hour at :15"`, `v click button "Monthly"`, `v select "Day" "Last day"`, `v wait "Every month on the last day at 09:00"`, `v click button "Weekly"`, `v click button "Wednesday"`, `v fill "Time" "10:30"`, `v wait "Every Monday, Wednesday at 10:30"`, `v capture create-task/weekly-form`, `v click button "Create task"`, `v wait "Next run"`, `v capture create-task/weekly` and `v db "SELECT model, schedule FROM tasks WHERE instruction = 'Weekly haiku'"`. The summary matches each schedule. The task is saved with `verify-model-2` and `30 10 * * 1,3`.
- **Leave the instruction blank.** Run `v click link "New task"`, `v wait "verify-model (default)"`, `v fill "Instruction" "   "`, `v click-text "Advanced"`, `v fill "System prompt (optional)" "Be brief"`, `v snapshot`, `v capture create-task/blank` and `v api POST /tasks '{"instruction":"  ","system_prompt":"Be brief"}'`. `Create task` is disabled, and the API returns 422.
- **Choose a repository.** Open the list. Run `v click link "New task"`, `v wait "Connect GitHub to choose repositories"`, `v capture create-task/blocked` and `v click combobox "Repository"`. With GitHub connected, the list opens. **Here, the last command fails after 10 seconds, because the field is disabled.** Stop, and report `task-repository` as failed.

## Gotchas

- Hourly and monthly schedules are only previewed, not saved.
- Choosing and clearing a repository needs GitHub, so it's part of `task-repository`. Tasks have no base branch: the agent works from each repository's default branch unless the instruction names another.
- The GitHub API address can't be changed, and verification must not use the user's GitHub App. To cover `task-repository`, the backend needs a setting for that address and the skill needs a GitHub stub. `test_prompts.py` covers the prompts and tools with a repository.
- Creating a task with `v api` doesn't prove that this form works.
- The stub LLM doesn't follow system prompts. This only shows what it was sent.
- The time zone is the browser's, so it depends on the computer.
