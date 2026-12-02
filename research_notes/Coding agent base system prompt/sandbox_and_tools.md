# Sandbox and tool-selection policy for the Coding Agent system prompt

Local context read (Dec 2026):
- `backend/src/coding_agent/core/agent/prompts.py`: `SANDBOX_PROMPT` = "To run commands or read web pages, call create_sandbox first." `CHAT_PROMPT` says "Answer directly when you can, and only use tools when they help", then "To run commands or read web pages, call create_sandbox first, once for each user message." `TASK_PROMPT` step 1 always creates a sandbox and clones. `CHAT_REPO_PROMPT` clones only "If you need its files".
- `tools.py`: `create_sandbox` docstring is one line ("Create the sandbox where the repository is cloned and all commands run."); `call_github_api` docstring does not say it can read files; `run_command`/`run_github_command` are one-liners that don't say they need the sandbox.
- `web_browser.py`: `_fetch` runs `curl` inside the sandbox ("Runs in the sandbox, so pages are only as reachable as they are for the agent's other commands"), and its description says "Needs the sandbox". So today reading one doc page forces a VM boot.
- Provider `instructions` strings are appended to the prompt: Lima ("Commands run as root in a Debian 13 VM ... Python, Go, Node.js, Rust ... installed"), native ("Commands run in a Linux VM backed by Apple's Virtualization.framework."), host workspace ("There is no VM: commands run directly on the user's computer. Only create, change or delete files in the current folder. Don't use sudo ...").
- `workspace.py` `run_command` already returns "Create the sandbox first" if the folder doesn't exist, which is the error-message hook for lazy creation.

## 1. What Anthropic, OpenAI and open-source agents recommend for tool choice and cheap-first use

### Takeaway
Every primary source says the same three things: describe in the tool definition and system prompt *when to use and when not to use* each tool, keep the tool set small with no ambiguous overlaps, and scale tool effort to task complexity. Newer Claude models over-trigger on forceful tool language, so the wording should be conditional ("Use X when ..."), not "always/first/MUST".

### Cited Findings
- Tool descriptions are "by far the most important factor in tool performance"; they should say what the tool does, "When it should be used (and when it shouldn't)", what each parameter means, and caveats; "Aim for at least 3–4 sentences for each tool description" — [Anthropic, Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)
- Same page: consolidate related operations into fewer tools because "Fewer, more capable tools reduce selection ambiguity"; return "only high-signal information" — [Anthropic, Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)
- `tool_choice: auto` is the default when tools are given; Claude Opus 5.5 / Sonnet 5.5 / Fable 5.1–5.2 reject forced `any`/`tool` with a 400, so "Prompting still influences which tool `auto` picks" is the only lever on those models — [Anthropic, Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)
- Newer models "might now overtrigger. The fix is to soften any aggressive language. Where you might have said 'CRITICAL: You MUST use this tool when...,' you can use more normal prompting such as 'Use this tool when...'" — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- Same page: "Instead of 'Default to using [tool],' add guidance such as 'Use [tool] when it would enhance your understanding of the problem.'" and "Instructions such as 'If in doubt, use [tool]' cause overtriggering"; use lower `effort` as a fallback if the model stays too aggressive — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- Same page offers a `<do_not_act_before_instructions>` snippet: "When the user's intent is ambiguous, default to providing information, doing research, and providing recommendations rather than taking action" — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- Counterweight: `<investigate_before_answering>`: "Never speculate about code you have not opened ... Never make any claims about code before investigating unless you are certain of the correct answer" — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- "More tools don't always lead to better outcomes"; namespace overlapping tools; error messages and truncation can "directly encourage agents to pursue more token-efficient strategies"; track number of tool calls and runtime in evals, "lots of redundant tool calls" signals a design problem — [Anthropic, Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- "One of the most common failure modes we see is bloated tool sets"; "If a human engineer can't definitively say which tool should be used in a given situation", the agent can't either; system prompts should sit at the "right altitude" between brittle hardcoded logic and vague guidance — [Anthropic, Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Same post: just-in-time retrieval keeps "lightweight identifiers (file paths, stored queries, web links, etc.)" and loads data at runtime; Claude Code uses a hybrid (CLAUDE.md up front, glob/grep just in time); trade-off: "runtime exploration is slower than retrieving pre-computed data" — [Anthropic, Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Effort scaling rules embedded in prompts: "Simple fact-finding requires just 1 agent with 3-10 tool calls"; prompt heuristics "examine all available tools first, match tool usage to user intent", "prefer specialized tools over generic ones"; early versions spawned "50 subagents for simple queries" and kept searching "when they already had sufficient results"; a tool-description rewrite gave "a 40% decrease in task completion time" — [Anthropic, Multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- OpenAI: "Use the system prompt to describe when (and when not) to use each function"; "Pass the intern test"; "Don't make the model fill arguments you already know"; "Combine functions that are always called in sequence"; "Aim for fewer than 20 functions available at the start of a turn" — [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- OpenAI on sandboxes: plain calls suffice if the workflow "only needs a short model response and no persistent workspace"; "If shell access is only one occasional tool, start with the hosted shell tool" rather than a sandbox agent — [OpenAI, Sandbox Agents](https://developers.openai.com/api/docs/guides/agents/sandboxes)
- Codex CLI prompt: "Unless the user explicitly asks for a plan, asks a question about the code, is brainstorming ... assume the user wants you to make code changes or run tools"; in interactive approval modes "hold off on running tests or lint commands ... because these commands take time to run and slow down iteration" — [openai/codex gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- SWE-agent ACI principles: "Actions should be simple and easy to understand for agents", "Actions should be compact and efficient", "Environment feedback should be informative but concise", "Guardrails mitigate error propagation and hasten recovery"; SWE-agent 18.0% vs shell-only 11.0% on SWE-bench Lite (GPT-4 Turbo) — [Yang et al., SWE-agent (arXiv 2405.15793)](https://arxiv.org/html/2405.15793v3)
- SWE-agent ablation: an iterative search tool (12.0%) did worse than no search tool (15.7%) because agents stepped through every match and exhausted budget; summarized search scored 18.0%; editing with lint guardrail 18.0% vs 15.0% without — [SWE-agent paper](https://arxiv.org/html/2405.15793v3)
- SWE-agent: successful runs median $1.21 and 12 steps vs unsuccessful mean $2.52 and 21 steps; probability of eventual edit success fell from 90.5% to 57.2% after one failed edit — [SWE-agent paper](https://arxiv.org/html/2405.15793v3)

### Inferences
- The current `SANDBOX_PROMPT`/`CHAT_PROMPT` line "To run commands or read web pages, call create_sandbox first" is a blanket default of exactly the kind Anthropic says causes overtriggering, and it ties web reading to the VM. Replace with a conditional ladder (wording proposed under Q3).
- Proposed cheapest-first ladder, in order:
  1. Answer from knowledge: general concepts, language/library semantics, design trade-offs, code the user pasted.
  2. `web_browser` for one known URL (docs, changelog, issue) when facts may be newer than training or version-specific.
  3. `call_github_api` to read a few specific files, list a directory, read issues/PRs/commits/diffs, without cloning. GitHub's Contents API handles files up to 1 MB fully, 1–100 MB only with the raw media type, and directories up to 1,000 entries (use the Git Trees API beyond that) — [GitHub REST contents](https://docs.github.com/en/rest/repos/contents).
  4. Sandbox + clone only when the work needs a working tree: editing and committing, running code/tests/builds/linters, searching across many files (grep), or reading more than a handful of files.
- `call_github_api`'s docstring should name file reading explicitly, or the model won't know it's an option. Today it says only "Call the git host's REST API ... return the JSON response".
- `TASK_PROMPT` (default, repo tasks that end in a PR) legitimately always needs the sandbox; keep step 1 there. The ladder matters for chats and custom-system-prompt tasks.

### Gaps
- No primary source quantifies how much a "when not to use" sentence reduces calls for an expensive tool specifically; the 40% figure is for description rewrites in general.
- Didn't fetch OpenHands' system prompt; can't cite its tool-choice wording.

## 2. How cloud-sandbox products decide when to start environments; cost/latency data

### Takeaway
Hosted coding agents (Codex cloud, Copilot coding agent) always start an environment for a task because each task ends in code changes; they cut startup cost with deterministic setup scripts and caching, not by skipping the environment. Chat-style and framework agents increasingly provision lazily, on the first tool call that needs it. MicroVM sandboxes start in roughly 0.15–0.7 s; there's no published Lima boot benchmark, so measure locally.

### Cited Findings
- Codex cloud: creates a container, checks out the repo, runs the setup script (and a maintenance script on cached resume), then applies agent-phase internet settings; setup results are cached and invalidated when setup script, maintenance script, env vars or secrets change; agent-phase internet is off by default — [OpenAI, Codex cloud environments](https://developers.openai.com/codex/cloud/environments), [Agent internet access](https://developers.openai.com/codex/cloud/agent-internet)
- Copilot coding agent: `copilot-setup-steps.yml` runs before Copilot starts; letting Copilot discover dependencies by trial and error "can be slow and unreliable, given the non-deterministic nature of large language models (LLMs)"; `timeout-minutes` max 59 — [GitHub Docs, Customize the agent environment](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment)
- Lazy provisioning in frameworks: "The backend resolves lazily, and a tool that never touches it never provisions a sandbox"; one sandbox per durable thread — [LangSmith managed deep agents sandboxes](https://docs.langchain.com/langsmith/python/managed-deep-agents-sandboxes)
- "The toolset creates the sandbox on the first tool call and deletes it when the run ends"; if the worker is killed, the backend's lifetime cleans up — [Apache Airflow common-ai sandbox configuration](https://airflow.apache.org/docs/apache-airflow-providers-common-ai/1.1.0/sandbox/configuration.html)
- Kubernetes Agent Sandbox example provisions a pod on a session's first tool call and reuses it; Cloudflare's example starts the sandbox on first use (from search summary; not opened individually) — [k8s Agent Sandbox example](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/sandboxed-tools/), [Cloudflare Agents sandbox](https://developers.cloudflare.com/agents/tools/sandbox/)
- OpenAI Agents SDK sandbox runner order: reuse live session, resume from `RunState`, resume from serialized state, else create fresh — [OpenAI, Sandbox Agents](https://developers.openai.com/api/docs/guides/agents/sandboxes)
- Startup latency: E2B create measured at 717 ms (Blaxel 2,824 ms) in an independent comparison — [LogRocket](https://blog.logrocket.com/comparing-ai-agent-sandbox-platforms-e2b-modal-daytona-and-more/); E2B resume about 1 s, pause about 4 s per GiB RAM per its persistence docs as summarized by [Fly.io](https://fly.io/learn/sprites-vs-e2b-vs-modal-vs-daytona/); vendor-stated ~150 ms from snapshot is not independently verified (search summary)
- Lima `vz` is the default macOS driver since Lima v1.0 (macOS ≥ 13) — [Lima docs, vz](https://lima-vm.io/docs/config/vmtype/vz/); no published boot-time figures found.

### Inferences
- A full Lima VM boot is far slower than snapshot-restored microVMs (likely tens of seconds incl. provisioning, but unmeasured here), so a wasted `create_sandbox` on a knowledge question costs more in this app than in E2B-backed products. Measure `time limactl start` for the app's template and put the number in the `create_sandbox` description ("takes about N seconds").
- Copilot's lesson applies: the sandbox's preinstalled toolchain (Lima instructions already list Python/Go/Node/Rust) saves trial-and-error calls once the sandbox exists.

### Gaps
- No public data on Devin or Jules environment start policy or latency was gathered in this pass.
- No primary dataset on how often coding agents create environments unnecessarily.

## 3. Prompt vs tool description vs lazy creation in code

### Takeaway
Use both: lazy creation in code removes the class of errors (forgot to create, created needlessly up front) and a whole tool call, while prompt and descriptions still steer the model away from tools that would trigger a boot. Evidence favors code guardrails over prompt-only rules (SWE-agent guardrails, OpenAI "offload the burden", Copilot "deterministic setup"), and Anthropic warns prompt-only "MUST" rules over-trigger.

### Cited Findings
- "Combine functions that are always called in sequence" and "Don't make the model fill arguments you already know" — [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling). `create_sandbox` is always followed by `run_command`/`run_github_command`.
- "Guardrails mitigate error propagation and hasten recovery" (lint-on-edit raised 15.0% to 18.0%) — [SWE-agent paper](https://arxiv.org/html/2405.15793v3)
- Error messages can steer agents toward efficient behavior and show correct usage — [Anthropic, Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- Lazy creation is the standard design in LangSmith, Airflow, k8s Agent Sandbox examples — [LangSmith](https://docs.langchain.com/langsmith/python/managed-deep-agents-sandboxes), [Airflow](https://airflow.apache.org/docs/apache-airflow-providers-common-ai/1.1.0/sandbox/configuration.html)
- Forced tool choice is unavailable on the newest Claude models, so ordering can't be enforced by API — [Anthropic, Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)

### Inferences
- Recommended design:
  1. Code: drop `create_sandbox` as a model-facing tool, or keep it but make `run_command`, `run_github_command` and (if kept in-VM) `web_browser` call `sandbox_provider.create()` when the sandbox doesn't exist. Set `sandbox_created = True` before creating, as `create_sandbox` already does, so cleanup still works (the verify-vm-cleanup skill covers this path).
  2. Code: run `web_browser`'s fetch on the host (or a non-VM fetch path) so reading one doc page never boots a VM. If the in-sandbox network policy must apply, say in the description that it starts the sandbox.
  3. Descriptions: put cost and when-not-to-use into the tools that trigger a boot.
  4. Prompt: one short ladder paragraph replacing the "call create_sandbox first" line.
- Proposed tool descriptions (lazy variant):
  - `run_command`: "Run a shell command in the sandbox and return its exit code and output. The first call starts the sandbox, which takes about N seconds, so don't use it for things you can answer yourself or read with call_github_api or web_browser. Use it to build, test, run code, or search many files. Chain related commands with && instead of making several calls."
  - `call_github_api`: "Call the git host's REST API (base URL in the instructions) and return the JSON. Doesn't need the sandbox. Use it to read a few files (GET /repos/<repo>/contents/<path>?ref=<branch>), list a folder, or read issues, pull requests, commits and diffs. To read or search many files, or to change code, clone the repository instead."
  - `run_github_command`: "Run a git command in the sandbox, starting it if needed. ... Clone only when you need to change code, run it, or read or search more files than call_github_api can handle in a few calls."
  - `web_browser`: "Read one web page ... Doesn't need the sandbox." (if moved to host)
- Proposed `CHAT_PROMPT` paragraph replacing "To run commands or read web pages, call create_sandbox first, once for each user message":
  "Use the cheapest way to get what you need. Answer from what you know when that's enough. To read a web page, use web_browser. To read a few files, issues or pull requests, use call_github_api. Use the sandbox, through run_command or run_github_command, only when you need to run code, change files, or read or search many files: the first command starts it, which is slow. Between messages, only the files in its folder are kept: installed packages and running processes may be gone. Check which files are already there before starting over."
- Proposed `SANDBOX_PROMPT` (custom-system-prompt tasks): "Use the sandbox, through run_command or run_github_command, only when the task needs commands or a copy of the repository; the first command starts it, which is slow. Your last message is saved as the task's result."
- `TASK_REPO_PROMPT`: change "To use the repository, clone it into the sandbox" to "If the task needs the repository's files beyond a few reads with call_github_api, clone it ...".
- If `create_sandbox` stays as an explicit tool (eager variant), its description should read: "Start the sandbox VM where commands run. Takes about N seconds and uses memory, so only call it when you'll need to run commands or clone the repository. Not needed for call_github_api or answering from knowledge." and `run_command` should return "The sandbox isn't running. Call create_sandbox first." (already done by the host workspace provider; check Lima/native).

### Gaps
- No controlled study comparing prompt-only vs lazy-creation sandbox policies; recommendation is based on design guidance and framework conventions. Verify with an eval tracking create_sandbox rate on knowledge-only chat prompts.

## 4. Describing sandbox VM vs running directly on the host

### Takeaway
State the environment as facts the model can act on (where commands run, what's installed, what persists, what is off-limits, network), via the provider-specific `instructions`, and keep tool names identical so the policy text doesn't fork. Codex keeps sandbox/approval mode in an injected environment section and changes behavior (e.g. when to run tests) per mode.

### Cited Findings
- Codex CLI prompt has a "Sandbox and approvals" section; behavior varies by mode: in "never" approval mode "you can proactively run tests, lint"; in interactive modes "hold off on running tests or lint commands ... because these commands take time to run" — [openai/codex gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Codex cloud separates setup (full internet) from the agent phase (internet off by default, allowlist optional), and removes secrets before the agent phase — [OpenAI, Codex cloud environments](https://developers.openai.com/codex/cloud/environments)
- Anthropic: write descriptions like onboarding "a new hire"; OpenAI: "Pass the intern test" — [Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), [OpenAI Function calling](https://developers.openai.com/api/docs/guides/function-calling)

### Inferences
- Keep the current split: shared policy in `prompts.py`, environment facts in each provider's `instructions`. Gaps in today's strings:
  - Native provider says only "Commands run in a Linux VM backed by Apple's Virtualization.framework." Add OS, user (root?), installed toolchains, and network, matching Lima's.
  - Host workspace string is good on boundaries; add that there's no startup cost, so "sandbox is slow" text shouldn't be shown. Make the cost sentence come from the provider (e.g. a `startup_note` attribute) rather than hardcoding it in `CHAT_PROMPT`.
  - Proposed host wording: "There is no VM: commands run directly on the user's computer, in a folder made for this chat, and start instantly. Only create, change or delete files in that folder. Don't use sudo, install anything outside it, or read files unrelated to the task. Stop any background processes you start. Ask before running anything that could affect the rest of the computer."
  - Proposed VM wording: "Commands run as root in a disposable Debian 13 VM, so they don't need sudo and can't affect the user's computer. Python, Go, Node.js, Rust (cargo) and common build tools are installed. Starting the VM takes about N seconds."

### Gaps
- No source compared model behavior under "VM" vs "host" wording; risk calibration on host mode is a judgment call.

## 5. Planning tool use (todos) and parallel tool calls

### Takeaway
Use the todo tool only for multi-step work, never for simple questions, and keep exactly one item in progress. Ask explicitly for parallel independent calls; Claude does it often by default and can be pushed to about 100%.

### Cited Findings
- Codex: "Do not use plans for simple or single-step queries that you can just do or answer immediately"; "plans are not for padding out simple work with filler steps"; use a plan when the task is non-trivial and long, has phases/dependencies, ambiguity, or the user asked for several things; "exactly one item in_progress at a time"; don't repeat the plan after updating it — [openai/codex gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Codex: "Parallelize tool calls whenever possible - especially file reads"; prefer `rg` over `grep` — [openai/codex gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Anthropic `<use_parallel_tool_calls>` snippet: "If you intend to call multiple tools and there are no dependencies between the tool calls, make all of the independent tool calls in parallel ... if some tool calls depend on previous calls ... call them sequentially. Never use placeholders or guess missing parameters"; this raises parallel calling to "about 100 percent"; parallel bash "can even bottleneck system performance" — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- Parallel subagents plus 3+ parallel tools per subagent "cut research time by up to 90% for complex queries" — [Anthropic, Multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Note-taking/to-do lists let agents "track progress across complex tasks" — [Anthropic, Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- OpenAI: `parallel_tool_calls: false` limits to zero or one call per turn — [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling)

### Inferences
- `TASK_PROMPT` step 3 ("Plan the change with the write_todos tool before editing") is right for repo tasks. Add to `CHAT_PROMPT`: "Use write_todos only for work with several steps, not for questions you can answer directly."
- Add one parallel line to the shared prompt: "When calls don't depend on each other, such as reading several files with call_github_api, make them in the same turn."
- Lazy creation and parallel calls interact: two parallel `run_command` calls before the sandbox exists must not boot two VMs. Guard creation with a per-task lock in the provider.
- Under the Lima provider, parallel `run_command` calls share one VM; Anthropic's warning about parallel bash bottlenecks suggests limiting concurrency per sandbox.

### Gaps
- No data on parallel tool-call rates for non-Claude models the app may use via LangChain.
