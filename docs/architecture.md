# loom.code architecture

How the desktop app, API, worker, agent, database, and sandbox fit together.
For setup and day-to-day behavior, see [README.md](../README.md), [ui/README.md](../ui/README.md), and [backend/README.md](../backend/README.md).

## Components

```mermaid
flowchart TB
  subgraph Desktop["Tauri desktop app"]
    UI["React UI"]
    Shell["Rust shell"]
  end

  UI -->|"HTTP, bearer token"| API["FastAPI API :8000"]
  Shell -->|"sidecar or launchd"| API
  Shell -->|"sidecar or launchd"| Worker

  API --> DB[(SQLite)]
  Worker --> DB
  Worker -->|"spawns"| RunProc["Run process"]
  RunProc --> Agent["LangChain agent"]
  Agent --> Sandbox["Sandbox provider"]
  Sandbox --> Lima["Lima VM"]
  Sandbox --> Folder["Workspace folder"]
  Agent --> LLM["OpenAI-compatible LLM"]
  Agent --> GitHub["GitHub REST API"]
```

| Component | Location | Responsibility |
| --- | --- | --- |
| React UI | [ui/src](../ui/src) | Tasks, chats, history, settings, skills, integrations. Talks to the API through Tauri's HTTP plugin. |
| Tauri shell | [ui/src-tauri/src](../ui/src-tauri/src) | Runs the backend as a sidecar in development, or as launchd agents in the built macOS app. Owns backend version switching and log files. |
| API | [core/api](../backend/src/loom_code/core/api) | FastAPI app on `127.0.0.1:8000`. Token-authenticated CRUD for tasks, runs, chats, settings, variables, integrations, and skills. Never runs agent work. |
| Worker | [core/worker](../backend/src/loom_code/core/worker) | Single-writer loop. Starts due or pending task runs, serves chat replies on a separate thread, cleans up interrupted sandboxes. |
| Run process | [core/worker/run_process.py](../backend/src/loom_code/core/worker/run_process.py) | One subprocess per task run, in its own process group, so cancellation and timeouts can kill the whole tree. |
| Agent | [core/agent](../backend/src/loom_code/core/agent) | LangChain `create_agent` loop with tools, prompts, middleware, model selection, and the sandbox lifecycle. |
| Database | [core/database](../backend/src/loom_code/core/database) | SQLAlchemy store base and engine, Alembic migrations, upgrades from before Alembic, app-generated data (encryption salt). |
| Sandbox | [core/sandbox](../backend/src/loom_code/core/sandbox) | Chooses and implements command isolation: Lima VM or a bare workspace folder. |
| Git/GitHub | [core/git](../backend/src/loom_code/core/git) | GitHub App or PAT authentication, REST calls, git credential injection, and a push guard. |
| Settings | [core/settings](../backend/src/loom_code/core/settings) | Single-row user config: LLM, GitHub, sandbox. Secrets encrypted at rest. |
| Integrations | [core/integrations](../backend/src/loom_code/core/integrations) | Jira, Linear, Sentry, Confluence, Notion, Context7 tool instances; tools run in the backend, not the sandbox. |
| Skills | [core/skills](../backend/src/loom_code/core/skills) | Saved instruction files, extracted from text or a GitHub source, shown to the agent on demand. |
| Variables | [core/variables](../backend/src/loom_code/core/variables) | Named secrets (encrypted) and plain variables available to integrations. |
| Security | [core/security](../backend/src/loom_code/core/security) | Fernet encryption, secret redaction, private file permissions. |
| Entry points | [api.py](../backend/src/loom_code/api.py), [worker.py](../backend/src/loom_code/worker.py), [sidecar.py](../backend/src/loom_code/sidecar.py) | `api`, `worker`, and `run <id>` commands. The sidecar wraps them for the desktop app. |

### Process and concurrency model

- The API and worker are separate processes sharing one SQLite file.
- One worker at a time, enforced by an `flock` on `loom-code.worker.lock` ([worker.py](../backend/src/loom_code/core/worker/worker.py)).
- One task run at a time, and one chat reply at a time. A task run and a chat reply can overlap, each with its own VM.
- The worker scans every 60 seconds when idle. Due scheduled tasks go before one-time tasks, and a run is never interrupted by another.
- Each task run is its own process, so killing it also kills the commands it started. The parent closes the run's stdin; the run's sidecar watches for EOF and kills its process group.
- On startup the worker deletes sandboxes left by unfinished runs and replies, then marks those runs failed (or cancelled if they were cancelling). They are not retried.

### API surface

All routes except `/healthz` require `Authorization: Bearer <token>` from `~/.loom-code/api-token`. `TrustedHostMiddleware` blocks DNS rebinding; CORS is limited to localhost origins.

| Prefix | Routes |
| --- | --- |
| `/tasks` | create, list, get, update, delete, bulk delete, retry, cancel, runs, logs |
| `/runs` | logs by run |
| `/chats` | create, list, get, rename, change model, send message, cancel, bulk delete, delete |
| `/config` | get, update LLM, GitHub, sandbox |
| `/variables` | list, put, delete |
| `/integrations` | list, create, update, delete instances |
| `/skills` | list, extract from text, extract from GitHub, update, enable/disable, delete |
| `/models`, `/repos` | LLM model list, GitHub repository list |

## Database models

One SQLite database at `~/.loom-code/data/loom-code.db`, accessed with the [SQLAlchemy ORM](https://docs.sqlalchemy.org/en/20/orm/). Each domain defines its tables in a `tables.py`. Every store subclasses [`Store`](../backend/src/loom_code/core/database/store.py):

- A new connection per session (`NullPool`), so API threads don't share one ([engine.py](../backend/src/loom_code/core/database/engine.py)).
- `_session()` begins with `BEGIN`. `_transaction()` begins with `BEGIN IMMEDIATE`, for anything that reads before it writes: a deferred transaction that has read fails at once, instead of waiting, if the other process is writing.
- Check-then-write operations that must be atomic, like `claim_reply` and `delete_task`, are single `UPDATE`/`DELETE` statements run through `rows_changed`.
- 30-second busy timeout for the other process.
- Timestamps stored as fixed-width UTC text so they sort correctly.
- The database file is `chmod 600` because `user_config` holds encrypted secrets.

```mermaid
erDiagram
  TASKS ||--o{ RUNS : "has"
  RUNS ||--o{ LOGS : "has"
  CHATS ||--o{ CHAT_MESSAGES : "has"
```

Standalone tables: `user_config`, `variables`, `integration_instances`, `skills`, `system_data`.

### tasks

[core/tasks/tables.py](../backend/src/loom_code/core/tasks/tables.py)

| Column | Notes |
| --- | --- |
| `id` | UUID |
| `title` | Optional, user-facing only. The agent never sees it. |
| `instruction` | Required. |
| `system_prompt` | Replaces the default task instructions; `NULL` keeps the default. |
| `repo`, `repos` | `repos` is a JSON array; `repo` is the first one, kept for compatibility. |
| `base_branch` | `NULL` without a repo. |
| `model` | `NULL` means the LLM server's default at run time. |
| `timeout_minutes` | Default 15, max 720. |
| `queued` | 1 when a one-time or retry run is waiting. |
| `schedule`, `timezone`, `next_run_at` | Cron, IANA zone, and the next due time. `NULL` schedule means one-time. |

A task has no stored status. It is derived at read time from its latest run: `queued` means pending, otherwise the newest run's status, otherwise scheduled or cancelled.

### runs

One row per attempt. `status` is `running`, `success`, `failed`, `cancelling`, or `cancelled`. A partial unique index allows only one unfinished run per task. `result` is the agent's final message; the UI parses a fenced `results` JSON block from it for labelled outcomes and finds pull request URLs.

### logs

One row per log entry, `{id, run_id, log JSON}`. `id` is the `INTEGER PRIMARY KEY` (the SQLite `rowid`) and the sequence number the UI uses for incremental polling. Logs are redacted before insert.

### chats and chat_messages

[core/chats/tables.py](../backend/src/loom_code/core/chats/tables.py)

- `chats` holds the repo set, base branch, model, and a JSON `history` (the summarized message list).
- `chat_messages` holds every message with `role`, `content`, `status`, a JSON `steps` list of tool calls, and `in_history`.
- A partial unique index allows one unfinished reply per chat. Pending replies are the worker's chat queue.
- When a reply finishes, messages up to it are marked `in_history = 1` and the summarized history replaces the chat's `history`.

### user_config

A single row (`id = 1`) holding JSON for `llm`, `github`, and `sandbox`. Secret fields (`llm.api_key`, `github.app_private_key`, `github.api_token`) are Fernet-encrypted. If a secret can't be decrypted, that whole section is dropped from the returned config so the user can re-enter it.

The Fernet key is derived from a random salt in `system_data` plus `~/.loom-code/data/loom-code.key`. Losing either makes existing secrets unrecoverable.

### variables

`name`, `value`, `secret`, `updated_at`. Secrets are encrypted; the API never returns their values.

### integration_instances

One row per configured instance: `integration_id`, display `name`, `slug` (used in tool names), status, JSON `secrets` (names only), JSON `static` (plain values), and timestamps. `UNIQUE (integration_id, slug)` keeps tool names unique.

### skills

`name`, `description`, `content`, `source` (file or URL), `enabled`, `updated_at`.

### system_data

Key-value store for app-generated data. Currently the encryption salt.

### Versioning and upgrades

- [Alembic](https://alembic.sqlalchemy.org/) migrations live in [database/migrations/versions](../backend/src/loom_code/core/database/migrations/versions). `0001_baseline` is the schema of version 8, the last before Alembic.
- `PRAGMA user_version` is 9 once Alembic manages the database, so apps from before Alembic refuse it. Versions 0–8 are first upgraded by [legacy_upgrade.py](../backend/src/loom_code/core/database/legacy_upgrade.py), whose SQL is frozen.
- A store opening a new database migrates it to the latest revision. Opening one at any other revision raises `OutdatedDatabaseError` ([schema.py](../backend/src/loom_code/core/database/schema.py)).
- [upgrade.py](../backend/src/loom_code/core/database/upgrade.py) upgrades in one transaction, after backing up the file to `loom-code.db.before-<revision>`.
- To change a table, edit its `tables.py`, then generate a migration from `backend/` against a scratch database ([alembic.ini](../backend/alembic.ini)): `uv run alembic upgrade head && uv run alembic revision --autogenerate --rev-id 0003_<name> -m "<what changes>"`. Review it, since SQLite changes often need batch mode. `test_tables_match_the_migrations` fails until the migration matches the tables.
- Upgrades take the worker lock, because an older worker or run would still be reading the old tables. A failed upgrade rolls back and leaves the database unchanged.

## Sandbox design and implementation

The sandbox is the boundary between agent commands and the host. It is chosen per agent invocation, not per task, and it is created lazily on the first command.

### Provider protocol

[core/agent/context.py](../backend/src/loom_code/core/agent/context.py)

```python
class SandboxProviderProtocol(Protocol):
    instructions: str                       # appended to the system prompt
    def create(self, id: str) -> None: ...
    def stop(self, id: str) -> None: ...
    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess: ...
```

The id is the run's id for tasks and the chat's id for replies, because each run needs an empty folder and its own VM.

### Selection

[worker.py](../backend/src/loom_code/worker.py) `_create_sandbox_provider` picks:

1. `sandbox.enabled == false` → `WorkspaceSandboxProvider` (no isolation).
2. Otherwise → `LimaSandboxProvider`.

### Lifecycle

- Tools call `ensure_sandbox(context)` before every command ([tools.py](../backend/src/loom_code/core/agent/tools.py)).
- Creation is guarded by a lock. `sandbox_created` is set before `create()` so a failed start is still cleaned up; `sandbox_ready` is set after.
- `Agent._context` is a context manager. On exit it sets `closed`, so no new sandbox can start, then calls `provider.stop(id)` if one was created.
- A chat reply uses the chat id, so its folder survives between replies while its VM does not: packages installed outside the folder are lost, files inside it stay.

### Lima provider

[core/sandbox/lima.py](../backend/src/loom_code/core/sandbox/lima.py)

- Workspace: `~/.loom-code/sandbox/<id>`.
- VM name: `loom-code-sandbox-<first 12 chars of id>`. The truncation keeps Lima's Unix socket path under macOS's 104-character limit.
- `create`: `limactl clone --mount-only=<workspace>:w <base-vm> <name>`, then `limactl start`. Only the workspace is mounted, writable.
- `run_command`: `limactl shell --workdir=<workspace> <name> sudo --set-home bash -lc <command>`, captured with `subprocess.run`. Commands run as root.
- `stop`: `limactl stop`, then always `limactl delete --force`.
- `discard`: `limactl delete --force` in any state, then `discard_unfinished_build()`.

### Base VM

[core/sandbox/base_vm.py](../backend/src/loom_code/core/sandbox/base_vm.py), [base.yaml](../backend/src/loom_code/core/sandbox/base.yaml)

- The base VM name is `loom-code-base-<sha256(base.yaml)[:8]>`, so editing the template triggers a rebuild.
- Built once under an `flock` on `~/.loom-code/sandbox-base.lock`, because tasks, chats, and evals can need it at the same time.
- Build steps: create `loom-code-base-building`, start with a 30-minute timeout, run a check script (gcc, git, python, pip, go, node, npm, cargo, clippy, rustfmt), stop, rename to the hashed name. On failure, delete the building VM.
- After a successful build, older `loom-code-base-*` VMs are deleted.
- The template uses Debian 13 with `mounts: []` so Lima doesn't mount the home folder. Provisioning installs build tools, Python, Go, Node.js, and Rust, and writes `/etc/loom-code-sandbox` as a done marker so it doesn't reinstall on every boot.
- `discard_unfinished_build()` deletes a leftover `loom-code-base-building` if the process that was building it was killed.

### Workspace provider (sandbox off)

[core/sandbox/workspace.py](../backend/src/loom_code/core/sandbox/workspace.py)

Gives each id a folder under `~/.loom-code/sandbox` and runs `bash -lc` directly as the current user. The environment is trimmed to `HOME`, `USER`, `LOGNAME`, `SHELL`, `TMPDIR`, locale, and `TERM`, plus:

- `PATH` with the backend's virtualenv removed, so tasks can't change the backend's packages.
- `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_TERMINAL_PROMPT=0`, and `GIT_CEILING_DIRECTORIES` pointing at the sandbox root.

There is no isolation: the agent can read and change anything the user can. The system prompt tells it not to, and the UI warns.

### Isolation boundaries and guardrails

- Lima mounts only the workspace; the home folder is not visible.
- Git credentials are injected per command as an `http.https://github.com/.extraheader`, not written to disk.
- `refused_push` in [git/command.py](../backend/src/loom_code/core/git/command.py) parses a shell command into git invocations and refuses force-pushes, remote branch/tag deletion, pushes without a branch, and pushes to the base or default branch. Risky git config (`alias.*`, `remote.*`, `push.*`) is refused too.
- `call_github_api` only allows `https://api.github.com`, so a prompt injection can't send the token elsewhere.
- Tool results pass through `SecretRedactionMiddleware`, which replaces detected secrets before they reach the model, and the agent is told not to use the placeholder.

### Cleanup

[core/sandbox/cleanup.py](../backend/src/loom_code/core/sandbox/cleanup.py), run as `uv run cleanup-sandboxes`

- Groups VMs and workspace folders by the id prefix they share.
- A sandbox is stale when its VM is missing or stopped and its last modified time is older than 24 hours (configurable with `--hours`).
- It reads the app database to keep saved chats and unfinished runs, and deletes nothing if the database can't be read.
- Previews by default; `--delete` removes the VM first, then the workspace.

### Cancellation and failure

- A run is cancelled by setting its status to `cancelling`. The worker waits on the run process and checks that status once a second; when it sees it, it kills the run's process group.
- A run that exceeds `timeout_minutes` is killed the same way.
- When the run process exits non-zero, times out, or is cancelled, `discard_sandbox(run_id)` deletes any Lima VM.
- With the sandbox off, a command that starts its own session (for example with `setsid`) can survive cancellation.
- Branches and pull requests already pushed stay on GitHub; the run's workspace files are kept.
