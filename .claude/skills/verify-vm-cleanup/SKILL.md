---
name: verify-vm-cleanup
description: Checks that Coding Agent's sandbox VMs still get deleted after crashes, restarts, cancels and deletes, using a TLA+ model and crash tests of the real code. Use when changing the worker, run processes, chat replies, sandbox creation or deletion, how runs or replies start and end in the database, or sidecar shutdown.
---

# Verify VM cleanup

**Property (`NoForgottenVM`):** while a run's or reply's VM exists, either the database still says it's unfinished, so the next worker will find it, or a worker has it on its list to delete.

**Harm:** otherwise, the app shows the work as ended, but no worker will look for its VM. The VM can keep using memory, and its commands can continue, including a `git push`. A chat's VM may be deleted by a later reply that uses the sandbox. The user can delete other VMs with `cleanup-sandboxes --delete`, but only if they're stopped, unused for 24 hours by default, and not for a saved chat or an unfinished run. It doesn't delete a running VM.

## Does my change matter?

Yes, if it changes anything in [coverage.json](coverage.json). Paths there are in `backend/src/coding_agent`. The check lists changes since `sync_commit`, including uncommitted ones, but ignores comments and formatting. A moved or renamed function counts as changed.

Also review the model if you add another way to create or delete a VM, end or delete a run or reply, or start or stop a worker. The check can't detect new functions.

## Run

Requires macOS, Java 11+, the [backend's packages](../../../backend/README.md) (`cd backend && uv sync`) and the sync commit in Git. From the repo root:

```sh
backend/.venv/bin/python .claude/skills/verify-vm-cleanup/scripts/check.py
```

It takes about 5 minutes. The first run downloads TLC 1.7.4 and checks its SHA-256. To check another copy of `backend/src`, add `--source <folder>`.

1. **Coverage:** compares the covered code with the sync commit.
2. **Model:** checks [VmCleanup.tla](model/VmCleanup.tla) with [baseline.cfg](model/baseline.cfg), the known findings and seven broken versions. The broken versions must fail, which shows that the property can catch them.
3. **Real code:** [crash_test.py](scripts/crash_test.py) kills real worker and run processes after each database commit and process start, and before and after each sandbox `limactl` command. Another worker then starts, and no VM may be left. It also tests the known findings. It uses temporary databases and home folders with a fake `limactl`, and stops if it would use the real one.

| Exit code | Meaning |
| --- | --- |
| 0 | Only the known findings failed, and the covered code is unchanged. **This doesn't mean the code is free of bugs.** |
| 1 | Something else failed, a known finding no longer happens, or a check couldn't run. |
| 2 | Only the known findings failed, but the covered code changed. The model needs a review. |

The configs and full output are in `results/`, which Git ignores. The next run replaces them.

## Read the results

Read every model result with the `/statechart` skill, using `VmCleanup.tla` and the check's config in `results/`. It shows how each violation happens in plain words, or a chart if the check passes and the model is small enough. If it isn't installed, or you can't start it, ask the user to run it. Until then, use the steps that the check prints, and match each one to the code named above it in the model.

To tell a bug from a modeling error, compare the model with the real code:

- **`NEW` in the real code:** start with that crash point. The name has the scenario, the process that was killed, and where. If its steps are possible in the app, it's a bug, even if the model passes. The model is then missing something.
- **Only the model fails:** check that each step in the counterexample is possible, and is one transaction, command or process change in the code. Reproduce it in `crash_test.py`. Treat the model as wrong until you do, or can show why that isn't possible.
- **`CHANGED`:** a finding may be fixed, or its crash point may have been renamed or removed. Check which before updating anything.
- **The crash test failed to run:** it may depend on something that was renamed, such as `_create_agent`. Fix the test without replacing any covered code.

Report bugs with their steps in the code. Don't weaken `NoForgottenVM`, add assumptions or add to the known findings to make the check pass. Only change product code if the user asked you to.

## Known findings

All of them happen in the real code with the fake `limactl`, but haven't been tried with real VMs. The user hasn't chosen to accept or fix them.

1. **`late-run-process`:** a worker dies, but its run's process doesn't stop right away. The next worker deletes the run's VM and marks the run as failed. During or after that, the old process creates a VM. Nothing makes the new worker wait for the old process. The gap is normally very short, so the test pauses the process.
2. **`late-command`:** a process dies on its own during `limactl clone`, but the clone continues. This can be a run's process, or the worker during a reply. The clone finishes after the cleanup and leaves a VM. `execute_run` doesn't kill the rest of the process group if the process has already exited. The real `limactl` might stop when it can't write its output, which hasn't been tested.
3. **`stop-fails`:** nothing crashes, but `limactl stop` fails when the agent finishes. `LimaSandboxProvider.stop` then skips `limactl delete`, `Agent._context` ignores the error, and the run or reply is saved as ended. A run's process exits with 0, so `execute_run` doesn't delete its VM. Replies don't have that check. How often the real `limactl stop` fails isn't known.

Each has its own setting in the model, which is off in `baseline.cfg`. This way, they don't hide other problems.

## Scope

- **Model:** every order of steps for two runs, one reply and two workers, with any number of worker restarts. Each run or reply happens once and creates at most one VM. A retry is like another run. `cleanup-sandboxes` can delete any VM at any time, which allows more than its real checks do. The baseline has about 60,000 states.
- **Real code:** one crash at each point in five scenarios: a successful run, a failed run process, a cancelled run, a reply, and startup after a run and reply were interrupted. It doesn't try every order or combination of crashes.
- **The baseline assumes:** the known findings don't happen. **All checks assume:**
  - `limactl delete --force` always works. If it fails, the code logs the error and continues, so a VM can be left.
  - `cleanup-sandboxes` uses the app's database. With another one, it can delete the VM of unfinished work, and the agent could then create a second one, which the model doesn't allow.
  - SQLite transactions and file locks work, including after a crash, and the Mac doesn't lose power.
  - A worker's lock is released when it dies.
  - A clone either creates a VM that can be deleted or leaves nothing, and killing a process group stops its clone.
- **Not covered:** whether `cleanup-sandboxes` keeps VMs and folders that are in use (`test_cleanup_sandboxes.py` covers that), running it in the crash tests, real Lima VMs, commands inside a VM, building the base VM, running without the sandbox, later replies in the same chat, database upgrades, launchd, PyInstaller and the Tauri app. The property also doesn't say how soon a VM is deleted.
- The crash test replaces the model's replies and DeepEval's tracing. It uses the real `create_sandbox` and `Agent._context`, but not `Agent.start_task` or `Agent.reply`. Review changes to those by hand.

## Update it

For an intended change to covered code:

1. Read the change, and update the matching step in `VmCleanup.tla`. Keep the comment that names its code. Split a step if the code now does it in more than one transaction or command.
2. If it adds a safeguard, add a broken version without it to the model and to `BROKEN` in [check.py](scripts/check.py). It must fail. Remove a broken version only if its safeguard no longer exists.
3. Update `crash_test.py` if there are new kinds of steps that it should stop at. Update `coverage.json` if code was added, moved or renamed.
4. If a known finding is fixed, make the fix the model's normal behavior. Remove the finding's setting, so that the model always allows what caused it. Also remove its entries from `FINDINGS` and `KNOWN_CRASHES`. Add a broken version with the old behavior, then update [Known findings](#known-findings).
5. Run the check. Apart from coverage, everything must be as expected.
6. After the change is committed, compare every covered function with the model. **Only once you've confirmed that the model describes the code at that commit**, set `sync_commit` to its full hash. Run the check again, which must exit with 0. Never change `sync_commit` just to get rid of exit code 2.

`/maintain-formal-verification-skill` can help if earlier changes were made without this check.
