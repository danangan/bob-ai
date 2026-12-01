# Create a task

A user can give the agent one-time or scheduled work on a GitHub repository. **In this setup, this journey fails when choosing a repository.**

## Sub-features

- `task-repository` chooses a GitHub repository.
- `task-title` gives the task an optional title.
- `task-create-once` creates a one-time task.
- `task-create-scheduled` creates a scheduled task.

## How to get to it (user POV)

- Choose `New task` in the sidebar. It's also the first page when the app opens.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- A connected GitHub App with access to a repository. **This isn't available.**

Steps:

- **Open the form.** Choose `New task`. Run `v click link "New task"` and `v wait "verify-model (default)"`. The form has the default model.
- **Enter the task.** Enter a title and an instruction. Run `v fill "Title (optional)" "Readme"` and `v fill "Instruction" "Update the readme"`. Both fields are filled in.
- **Preview a schedule.** Choose `Scheduled`. Run `v click button "Scheduled"`, `v wait "Every day at 09:00"` and `v capture create-task/schedule`. The default daily schedule and its time zone are shown.
- **Record what's missing.** Run `v wait "Set up the GitHub App in Settings"` and `v capture create-task/blocked`. The repository field explains the problem, and `Create task` is disabled.
- **Choose a repository.** Open the list. Run `v click combobox "Repository"`. With GitHub connected, the list opens. **Here, the command fails after 10 seconds, because the field is disabled.** Stop, and report `task-repository`, `task-title`, `task-create-once` and `task-create-scheduled` as failed.

## Gotchas

- The GitHub API address can't be changed, and verification must not use the user's GitHub App. To complete this journey, the backend needs a setting for that address and the skill needs a GitHub stub.
- The schedule preview doesn't prove that a scheduled task can be created.
- Creating a task with `v api` is setup for [managing tasks](./manage-tasks.md). It doesn't prove that this form works.
- The time zone is the browser's, so it depends on the computer.
