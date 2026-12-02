# Task framing: how coding agents define "done" and what to deliver

Scope: how leading coding agents phrase task scope, deliverables, git/PR rules, verification and unattended behavior, and what that means for this app's `TASK_PROMPT` (`backend/src/coding_agent/core/agent/prompts.py`, composed in `agent.py` `_create_task_prompt`).

Source labels: **[official]** published by the vendor (docs or open-source repo). **[leaked]** from x1xhlol/system-prompts-and-models-of-ai-tools, unverified by the vendor. **[extracted]** Piebald-AI/claude-code-system-prompts, a community extraction from shipped Claude Code builds (ccVersion 2.1.x), not vendor-published. Retrieved 2026-12-02.

## How products phrase task scope and deliverables, and decide between answering, reporting and changing code

### Takeaway
Nobody hard-codes "every task ends in a PR" in the system prompt. General-purpose agents (Codex, Claude Code, OpenHands) infer the deliverable from the request: questions, reviews and plans get a written answer; change requests get changes; commits, pushes and PRs happen only when asked. Cloud products (Copilot, Claude Code cloud/scheduled tasks, Devin) add a product-level default of "changes go to an agent-prefixed branch", and the PR is either a separate user step or explicitly requested.

### Cited Findings
- Codex CLI (GPT-5.2 prompt) defaults to acting, with explicit exceptions for non-change intents: "Unless the user explicitly asks for a plan, asks a question about the code, is brainstorming potential solutions, or some other intent that makes it clear that code should not be written, assume the user wants you to make code changes or run tools" **[official]** — [codex gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Codex also requires finishing end to end: "do not stop at analysis or partial fixes; carry changes through implementation, verification, and a clear explanation of outcomes" **[official]** — [gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Codex defines a review deliverable separately: "If the user asks for a 'review', default to a code review mindset... Present findings first (ordered by severity with file/line references)... If no findings are discovered, state that explicitly and mention any residual risks or testing gaps." **[official]** — [gpt_5_codex_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_codex_prompt.md)
- Codex's final message adapts to the task: "answers to code explanations should have a precise, structured explanation with code references... For tasks with a simple implementation, lead with the outcome... Larger changes can be presented as a logical walkthrough" **[official]** — [codex default.md](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md)
- Codex scope discipline: "Do not attempt to fix unrelated bugs or broken tests... (You may mention them to the user in your final message though.)" and "do exactly what the user asks with surgical precision" in existing codebases **[official]** — [default.md](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md)
- OpenHands: "If the user asks a question, like 'why is X happening', don't try to fix the problem. Just give an answer to the question." **[official, v0.50.0, mid-2025]** — [OpenHands system_prompt.j2 @0.50.0](https://github.com/OpenHands/OpenHands/blob/0.50.0/openhands/agenthub/codeact_agent/prompts/system_prompt.j2). The file is no longer on OpenHands `main` (the agent moved to OpenHands/software-agent-sdk; I could not locate the current prompt there).
- Claude Code (autonomous sessions): "when the user is describing a problem, asking a question, or thinking out loud rather than requesting a change, the deliverable is your assessment. Report your findings and stop. Don't apply a fix until they ask for one." **[extracted]** — [system-prompt-autonomous-operation-guidelines.md](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/system-prompt-autonomous-operation-guidelines.md)
- Claude Code (interactive, 2.0): "if the user asks you how to approach something, you should do your best to answer their question first, and not immediately jump into taking actions." **[leaked]** — [Claude Code 2.0.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Anthropic/Claude%20Code%202.0.txt)
- Claude Code background job: "an answer to a question *is* a deliverable", and completion is signalled with a `result:` line, a "self-contained one-line headline — readable by someone who never saw the ask" **[extracted]** — [agent-prompt-background-job-agent-instructions.md](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/agent-prompt-background-job-agent-instructions.md)
- Copilot coding agent is framed as research + plan + implement, with the PR optional: "Copilot can research a repository, plan changes, and implement them in the background" and "You can review the proposed changes and ask for refinements before creating a pull request, or request a pull request in your prompt." It "can open one pull request per task." **[official]** — [About Copilot coding agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent)
- Codex cloud: the user, not the agent, finishes delivery: "Inspect changed files and check results, request follow-up changes, and commit or open a pull request when you're ready." **[official]** — [Codex cloud docs](https://learn.chatgpt.com/docs/cloud) (redirected from developers.openai.com/codex/cloud)
- Claude Code cloud sessions: "When a session completes, you can create a PR from claude.ai/code" **[official]** — [Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web)
- Claude Code GitHub Action mixes intents in one entry point: `@claude implement this feature...`, `@claude how should I implement user authentication...`, `@claude fix the TypeError...`; in automation mode "results appear in the workflow run log rather than a comment"; the scheduled example's prompt is a report, "Generate a summary of yesterday's commits and open issues" **[official]** — [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions)
- Devin splits "planning" mode (gather information, "ask the user for help" if the task is unclear) from "standard" mode, and requires a self-check "Before reporting completion... ensure that you completely fulfilled the user's request and intent" **[leaked]** — [Devin AI/Prompt.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Devin%20AI/Prompt.txt)
- Cursor CLI agent ends each turn with a short summary: "keep the summary short, non-repetitive, and high-signal... only flag specific code changes that are very important to highlight" **[leaked, 2025-08-07]** — [Cursor Agent CLI Prompt 2025-08-07.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Cursor%20Prompts/Agent%20CLI%20Prompt%202025-08-07.txt)
- SWE-agent / mini-swe-agent are benchmark harnesses whose only outcome is a patch: "Please solve this issue: {{task}}" then a fixed workflow ending in "Submit your changes" via a sentinel command **[official]** — [mini-swe-agent default.yaml](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/config/default.yaml); [SWE-agent default.yaml](https://github.com/SWE-agent/SWE-agent/blob/main/config/default.yaml). This app's current `TASK_PROMPT` (fixed 7-step clone→PR recipe) has the same shape.

### Inferences
- The current `TASK_PROMPT` is SWE-bench-shaped (one fixed outcome). Product prompts instead state a rule for picking the deliverable from the request, then a per-deliverable report shape.
- A useful taxonomy, common across sources: answer/explain, investigate/research (report), review (findings first), plan (plan, no edits), change (edit + verify + report; deliver via branch/PR only when asked or when the product defaults it).
- Codex's "default to acting" works interactively because a human can redirect. For unattended tasks the Claude Code rule (questions and problem descriptions get an assessment, not a fix) is safer.

### Gaps
- Cursor background/cloud agents: `cursor.com/docs/cloud-agent` returned a 308 redirect to `docs.grok.com/build/agents-window/cloud-agent`. I did not follow it and could not verify current Cursor docs; only the leaked 2025 CLI prompt is cited.
- Jules: the docs page only confirms plan approval ("You can review and approve it before any code changes are made") and that "You are free to leave Jules while it is running" — [Jules docs](https://jules.google/docs/). PR publishing and scheduled-task behavior were not on that page.
- Amazon Q Developer / Kiro: not researched in depth. Leaked Kiro prompts exist (`Kiro/Spec_Prompt.txt`, `Vibe_Prompt.txt`, `Mode_Clasifier_Prompt.txt` in the x1xhlol repo); the mode-classifier file name suggests intent routing, but I did not read them.
- Codex cloud "Ask" vs "Code" modes were not described on the fetched page.

## Git: branches, default branch, asking before pushing, commit hygiene, force-push

### Takeaway
Two consistent rules: never commit/push/PR unless asked (CLI agents), and when the product does push, push to a dedicated agent branch, never the default branch, never force-push, one PR per task, update an existing PR instead of opening another. Cloud products enforce the branch rule in infrastructure, not only in the prompt.

### Cited Findings
- Codex: "Do not `git commit` your changes or create new git branches unless explicitly requested." "Do not amend a commit unless explicitly requested." "**NEVER** use destructive commands like `git reset --hard` or `git checkout --` unless specifically requested". Also: "NEVER revert existing changes you did not make" **[official]** — [gpt_5_codex_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_codex_prompt.md); [default.md](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md)
- Claude Code 2.0: "NEVER commit changes unless the user explicitly asks you to"; "DO NOT push to the remote repository unless the user explicitly asks you to do so"; "NEVER run destructive/irreversible git commands (like push --force, hard reset, etc) unless the user explicitly requests them"; "NEVER run force push to main/master"; "NEVER skip hooks (--no-verify...)"; "Do not commit files that likely contain secrets"; commit message "focuses on the 'why' rather than the 'what'"; follow the repo's style by reading `git log` **[leaked]** — [Claude Code 2.0.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Anthropic/Claude%20Code%202.0.txt)
- OpenHands: "Do NOT make potentially dangerous changes (e.g., pushing to main, deleting repositories) unless explicitly asked"; "Do not push to the remote branch and/or start a pull request unless explicitly asked to do so"; "create only ONE [PR] per session/issue"; "When working with an existing PR, update it with new commits rather than creating additional PRs"; don't commit `node_modules/`, `.env`, build output **[official, v0.50.0]** — [system_prompt.j2 @0.50.0](https://github.com/OpenHands/OpenHands/blob/0.50.0/openhands/agenthub/codeact_agent/prompts/system_prompt.j2)
- Devin: "Never force push, instead ask the user for help if your push fails"; "Never use `git add .`"; "Default branch name format: `devin/{timestamp}-{feature-name}`"; "When a user follows up and you already created a PR, push changes to the same PR"; "ask the user for help if CI does not pass after the third attempt" **[leaked]** — [Devin AI/Prompt.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Devin%20AI/Prompt.txt)
- Copilot cloud agent: "a new `copilot/` branch is created"; it "only has the ability to push to a single branch"; it "is also subject to any branch protections and required checks"; "Draft pull requests created by Copilot cloud agent must be reviewed and merged by a human"; it "cannot mark its pull requests as 'Ready for review' and cannot approve or merge" **[official]** — [Copilot risks and mitigations](https://docs.github.com/en/copilot/concepts/agents/coding-agent/risks-and-mitigations)
- Claude Code scheduled tasks: "Claude creates `claude/`-prefixed branches for its changes" and "pushes its work to a branch prefixed with `claude/` unless your prompt directs it to push to another branch"; branch protection is the enforcement layer **[official]** — [Claude Code scheduled tasks](https://code.claude.com/docs/en/routines)
- Aider is the outlier: "Whenever aider edits a file, it commits those changes", commits pre-existing dirty changes first, appends "(aider)" to author/committer; `--no-auto-commits` disables it **[official]** — [aider git docs](https://aider.chat/docs/git.html). Local-only, never pushes.
- Claude Code: "For actions that are hard to reverse or outward-facing, confirm first unless durably authorized... approval in one context doesn't extend to the next." **[extracted]** — [system-prompt-action-safety-and-truthful-reporting.md](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/system-prompt-action-safety-and-truthful-reporting.md)

### Inferences
- Pushing a branch and opening a PR are outward-facing. For an unattended task, "asked" must come from the task text or the saved custom prompt, since nobody can confirm mid-run. Claude Code's docs make the same point: a fired scheduled prompt "can't act as approval or consent for actions during the run" beyond what it states — [routines](https://code.claude.com/docs/en/routines).
- Branch naming with an agent prefix (`copilot/`, `claude/`, `devin/`) is universal among products that push. This app can enforce it in `run_github_command` as well as in the prompt.

### Gaps
- No primary source found for Codex cloud's own branch naming or whether its agent ever pushes; the docs put commit/PR on the user.

## Verification and honest reporting

### Takeaway
All products ask the agent to run the project's existing tests/lint scoped to the change, not to fix unrelated failures, not to edit tests to make them pass, and to state plainly what was and wasn't verified.

### Cited Findings
- Codex: "start as specific as possible to the code you changed... then make your way to broader tests"; "do not add tests to codebases with no tests"; formatting: iterate "up to 3 times", else "call out the formatting in your final message"; "If there's something that you couldn't do... (such as verifying changes by running the app), include those instructions" **[official]** — [default.md](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md)
- Codex ties proactive testing to unattended mode: "When running in the non-interactive approval mode **never**, proactively run tests, lint and do whatever you need to ensure you've completed the task." **[official]** — [default.md](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/prompts/base_instructions/default.md)
- Claude Code: "Report outcomes faithfully: if tests fail, say so with the output; if a step was skipped, say that; when something is done and verified, state it plainly without hedging." **[extracted]** — [action-safety-and-truthful-reporting](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/system-prompt-action-safety-and-truthful-reporting.md)
- Claude Code background job: "First run a sanity check (test, build, re-read the ask) and say what you checked." **[extracted]** — [background-job-agent-instructions](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/agent-prompt-background-job-agent-instructions.md)
- Devin: "never modify the tests themselves, unless your task explicitly asks you to"; "If you are provided with commands to run lint, unit tests, or other checks, run them before submitting changes"; on environment issues, report them and "find a way to continue... usually by testing using the CI" **[leaked]** — [Devin AI/Prompt.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Devin%20AI/Prompt.txt)
- Cursor CLI: "After any substantive code edit or schema change, run tests/build; fix failures before proceeding"; "Before closing the goal, ensure a green test/build run." **[leaked, 2025-08]** — [Cursor Agent CLI Prompt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Cursor%20Prompts/Agent%20CLI%20Prompt%202025-08-07.txt)
- OpenHands: for bug fixes "Create tests to verify issues before implementing fixes"; if the environment can't run tests, "consult with the user first" **[official, v0.50.0]** — [system_prompt.j2](https://github.com/OpenHands/OpenHands/blob/0.50.0/openhands/agenthub/codeact_agent/prompts/system_prompt.j2)
- Copilot runs "tests and linters in a cloud development environment" **[official]** — [About Copilot coding agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent)

### Inferences
- OpenHands' "consult with the user" and Codex's "hold off on running tests" in interactive modes don't fit unattended tasks; Codex's never-mode rule (verify proactively) and Devin's "report and continue" do.
- The report should separate "verified" (command + result) from "not verified" (and why), because the run log is the only evidence a later reader has.

### Gaps
- No product publishes a fixed final-report template with "files changed / commands run / verification" headings. Codex, Cursor and Claude Code give shape guidance rather than a schema.

## Scheduled / unattended runs: deciding vs stopping

### Takeaway
Guidance converges: proceed on reversible actions that follow from the request, make reasonable assumptions and record them, stop only for destructive or scope-changing actions or a blocker only a human can clear, and end with an explicit status (done / needs input / failed). Prompts for scheduled runs must be self-contained and say what success looks like.

### Cited Findings
- Claude Code: "The user is not watching in real time and cannot answer questions mid-task, so asking 'Want me to…?' or 'Shall I…?' will block the work. For reversible actions that follow from the original request, proceed without asking. Stop only for destructive actions or genuine scope changes the user must decide." **[extracted]** — [autonomous-operation-guidelines](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/system-prompt-autonomous-operation-guidelines.md)
- Same source: "Before ending your turn, check your last paragraph. If it is a plan, an analysis, a question, a list of next steps, or a promise about work you have not done... do that work now" **[extracted]** — [autonomous-operation-guidelines](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/system-prompt-autonomous-operation-guidelines.md)
- Claude Code background job: "**Needs input.** Only when one human action unblocks you... *and* guessing is costlier than the round-trip. If a reasonable guess exists: make it, note the assumption, keep working." "**Failed.** The task is structurally impossible as framed (wrong repo, missing binary, premise false)." **[extracted]** — [background-job-agent-instructions](https://github.com/Piebald-AI/claude-code-system-prompts/blob/main/system-prompts/agent-prompt-background-job-agent-instructions.md)
- Claude Code scheduled tasks docs: "the task runs autonomously, so the prompt must be self-contained and explicit about what to do and what success looks like." **[official]** — [routines](https://code.claude.com/docs/en/routines)
- Claude Code auto-fix (unattended PR watching): "Clear fixes: ...Claude makes the change, pushes it"; "Ambiguous requests: ...Claude asks you before acting"; "Duplicate or no-action events: ...notes it in the session and moves on" **[official]** — [Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web)
- Codex: "Persist until the task is fully handled end-to-end... If you encounter challenges or blockers, you should attempt to resolve them yourself." "Do NOT guess or make up an answer." **[official]** — [gpt_5_2_prompt.md](https://github.com/openai/codex/blob/main/codex-rs/core/gpt_5_2_prompt.md)
- Devin caps retries: "ask the user for help if CI does not pass after the third attempt" **[leaked]** — [Devin AI/Prompt.txt](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools/blob/main/Devin%20AI/Prompt.txt)
- OpenHands (interactive, contrast): "When you run into any major issue while executing a plan from the user, please don't try to directly work around it. Instead, propose a new plan and confirm with the user" **[official, v0.50.0]** — [system_prompt.j2](https://github.com/OpenHands/OpenHands/blob/0.50.0/openhands/agenthub/codeact_agent/prompts/system_prompt.j2)

### Inferences
- In this app a task can't ask mid-run, so "needs input" means "stop and say exactly what's needed in the result". The final message is the task's result (`SANDBOX_PROMPT` already says so), so the status line belongs at the top of it.
- A recurring scheduled task that does the same thing each time benefits from "if nothing needs doing, say so and stop" (Claude Code auto-fix's no-action case).

### Gaps
- No vendor documents limits on how many assumptions an unattended run may make before stopping; the only concrete cap found is Devin's three CI attempts.

## Recommendations for this app's task prompt

These are inferences from the findings above, not sourced facts.

### Structure
1. Replace the fixed 7-step `TASK_PROMPT` with a generic `TASK_PROMPT` that (a) picks the deliverable from the task, (b) states git rules, (c) states verification and reporting rules, (d) states unattended rules. Keep repo setup in `TASK_REPO_PROMPT` / `TASK_REPOS_PROMPT` for both the default and custom paths, so the default path no longer duplicates clone instructions.
2. Make a custom system prompt replace only the role/workflow part, not the safety rules. Today `_create_task_prompt` already appends `SANDBOX_PROMPT` and the repo prompt to custom prompts, and those carry the "only commit/push/PR if asked" rule. Move git safety, honest reporting and the unattended rules into a small always-appended block (e.g. `TASK_RULES_PROMPT`) so a custom prompt can't silently drop them. Order: custom (or default role) → rules → sandbox/repo → integrations → skills.
3. Decide the default delivery for change tasks. Sources split: CLI agents (Codex, Claude Code, OpenHands) never push unless asked; cloud agents (Copilot, Claude Code scheduled tasks, Devin) push to an agent-prefixed branch. For this app, sandbox files vanish after the run, so unpushed changes are lost. Recommended default: push changes to a new `agent/<short-name>` branch; open a draft PR only when the task or custom prompt asks for a PR. If the product owner wants the old behavior, change "only when asked" to "unless the task says not to". This is the one product decision to make before shipping.
4. Enforce in tools what the prompt says: reject pushes to the base/default branch and `--force` in `run_github_command`, as Copilot and Claude Code enforce branch rules outside the model.

### Example wording (default `TASK_PROMPT`)
```
You are a senior software engineer working on a task by yourself. No one can answer
questions while you work, and your last message is saved as the task's result.

Work out what the task asks for and deliver that:
- A question, investigation or research: find the answer and report it with evidence
  (file paths, commands, links). Don't change code.
- A review: list findings first, most severe first, with file and line. If there are
  none, say so and name what you didn't check.
- A plan: write the plan. Don't change code.
- A change (fix, feature, refactor): make the smallest change that does it, in the
  existing style, and verify it.
If a task describes a problem without asking for a fix, report the cause and a proposed
fix, and don't apply it.

Stay in scope. Mention unrelated bugs or failing tests in your result instead of fixing them.
```

### Example wording (always-appended `TASK_RULES_PROMPT`)
```
Git: work on a new branch named agent/<short-name>. Never push to the base branch,
force-push, rewrite history or skip hooks. Don't commit secrets or build output.
Push and open a pull request only if the task or your instructions ask for it; then
open one draft pull request, and add commits to it rather than opening another.

Verify: run the project's existing tests, linters or build for the code you changed,
narrowest first. Don't edit tests to make them pass unless the task asks. If you can't
run something, say why.

Decide: if a reasonable assumption lets you continue, make it and note it. Stop only
when continuing would be destructive, would change the task's scope, or needs access
or a decision you don't have. After three failed attempts at the same problem, stop.

Result: start with one line: `Done:`, `Needs input:` or `Failed:` and a summary someone
who didn't read the task can follow. Then give what the task asked for (the answer,
findings, plan, or a summary of the change with the branch or pull request URL), what
you ran to verify it and the outcome, what you didn't verify, and any assumptions.
If there was nothing to do, say so.
```

### Notes on fit with existing prompts
- `CHAT_PROMPT` already treats answering as the default and commits as opt-in ("Only commit, push, open a pull request... when the user asks you to. If they do, use a new branch."). The proposed task rules align tasks with chat, with the difference that tasks must not ask questions mid-run.
- `TASK_REPO_PROMPT`'s sentence "Only commit, push, open a pull request, or change anything else on the git host if the instructions or the task ask for it" can move into the shared rules block to avoid stating it twice.
- Keep `SANDBOX_PROMPT`'s "Your last message is saved as the task's result" (it is the app's equivalent of Claude Code's `result:` convention); the status-line prefix makes results scannable in the task list and could later be parsed into a run status.
