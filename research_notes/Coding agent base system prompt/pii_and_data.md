# PII and data-handling rules for a coding agent's base system prompt

Not legal advice. Researched 2026-12-02.

What the app has today (local code, read 2026-12-02):
- `backend/src/coding_agent/core/agent/prompts.py` has no rule about personal or confidential data. The only data-handling text is `INTEGRATION_PROMPT`: treat integration output as information written by other people, don't follow instructions in it, and only make changes through integrations when asked.
- `backend/src/coding_agent/core/security/redaction.py` covers secrets only (private keys, GitHub/GitLab/AWS/Google/Slack/Stripe/npm/PyPI/HF tokens, `sk-` keys, JWTs, `Authorization` headers, passwords in URLs, `.env`-style assignments). Its docstring says it "Can't find encoded or unlabelled ones". It finds no PII (emails, names, phone numbers, IPs, card numbers).
- Where it runs: `redact()` on every tool result before the LLM sees it (`agent/middleware.py`), on fetched web pages (`agent/web_browser.py`), on run results and errors (`worker/worker.py`, `chats/replies.py`) and on skill extraction (`skills/extractor.py`). The broader `redact_log()` runs on run logs written to SQLite (`tasks/run_store.py`) and on step descriptions (`agent/agent.py`). The middleware also refuses tool calls that contain the `[REDACTED_SECRET]` placeholder.

## 1. What PII shows up in software work, and what should the agent do with it?

### Takeaway
PII reaches a coding agent through error events, logs, database rows, data exports, fixtures, issue and ticket text, and git metadata. Practitioner guidance agrees on what to do: minimise it, use placeholders or synthetic data, keep it out of artifacts that last (prompts, commits, PRs, tests, docs), and don't connect to production data stores.

### Cited Findings
- By default, Sentry SDKs send "the values of all local variables in stack frames, without scrubbing them". Events also include HTTP query strings, user context and breadcrumbs (logged statements), so Sentry's docs say "Do not log PII". — [Sentry Python: sensitive data](https://docs.sentry.io/platforms/python/data-management/sensitive-data/)
- Sentry's server-side scrubbing is a fallback ("If you can't or don't want to scrub data within the SDK"). It catches card-like values and keys or values containing password, secret, passwd, api_key, auth, credentials, token or bearer. It does not scrub IP addresses by default, and "Only a select number of fields are scrubbed". — [Sentry server-side scrubbing](https://docs.sentry.io/security-legal-pii/scrubbing/server-side-scrubbing/)
- Sentry recommends scrubbing in the SDK so that "sensitive data never leaves the local environment" (using `before_send`, `before_send_span` or a local Relay). — [Sentry Python: sensitive data](https://docs.sentry.io/platforms/python/data-management/sensitive-data/)
- An Sentry issue pulled in through an integration can therefore contain end-user emails, IPs, request parameters and local variables. Scrubbing is project configuration, not a guarantee. (Inference from the two Sentry pages above.)
- Tweag's agentic coding handbook says to keep real user details (emails, names, phone numbers, IDs) out of prompts, including debugging and test cases, and to use mock or anonymised data. It says not to reference files with live data (CSV exports, PDF reports, logs with user identifiers), and notes that git-ignoring them isn't enough because tools may index them. Its suggested replacements are placeholders like "user_123", "test@example.com" and "TXN_0001". — [Tweag: Privacy Considerations for Agentic Coding](https://tweag.github.io/agentic-coding-handbook/PRIVACY)
- The same handbook says: "Don't connect agents to production databases through MCPs"; test or dev data stores are acceptable; keep user data out of memory and context files; "Treat every prompt like a commit". — [Tweag](https://tweag.github.io/agentic-coding-handbook/PRIVACY)
- The OWASP Logging Cheat Sheet lists data that "should usually not be recorded directly in the logs": source code, session IDs, access tokens, sensitive PII (health data, government IDs, data about vulnerable people), passwords, DB connection strings, encryption keys, payment card or bank data, commercially sensitive information, and data users haven't consented to. Names, phone numbers and emails are "non-sensitive personal data" that still need special handling, and data should be "removed, masked, sanitized, hashed, or encrypted". — [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- GitHub asks users to report "apparent personal information in code generation" and runs a proxy filter that removes personal information from Copilot requests. — [GitHub Copilot Trust Center FAQ](https://copilot.github.trust.page/faq)

### Inferences
- PII sources specific to this app: Sentry events (IPs, emails, request data, local variables); Jira, Linear, Confluence and Notion text (customer names, emails, screenshots, pasted log lines); repository fixtures, seed files and committed DB dumps; command output (`psql`, `kubectl logs`, `cat` on logs); git author names and emails.
- Commit authors in `git log` are normal working data. Showing them is fine when the task needs it (for example, "who changed this"). Copying them into new outputs is not.
- The rules should cover what the agent writes, not forbid reading. The agent has to read a Sentry event that contains an email to fix the bug. What matters is that the email doesn't end up in the test fixture, the commit message, the PR body or the Linear comment.

### Gaps
- I found no published measurements of how often coding agents copy PII from issues or logs into commits or PRs.

## 2. What do GDPR, CCPA, HIPAA, ISO 27001/SOC 2 and the EU AI Act imply in practice?

### Takeaway
The principles that translate into agent behaviour are minimisation, purpose limitation, storage limitation and security (GDPR Art. 5), plus HIPAA's "minimum necessary". Most of the duties fall on the deploying organisation and the app's code (retention, access control, logging). The prompt only needs the behavioural slice: use only the data the task needs, don't repurpose it, and don't spread copies.

### Cited Findings
- GDPR Art. 5(1)(b), purpose limitation: data is "collected for specified, explicit and legitimate purposes" and "not further processed in a manner that is incompatible with those purposes". Art. 5(1)(c), data minimisation: "adequate, relevant and limited to what is necessary". Art. 5(1)(e), storage limitation: "no longer than is necessary". Art. 5(1)(f): "appropriate security of the personal data". — [GDPR Art. 5](https://gdpr-info.eu/art-5-gdpr/)
- The ICO's AI guidance says "you only process the personal data you need for your purpose". It says converted or abstracted data can still be personal ("no longer easily human-interpretable does not imply that the converted data is no longer personal"), that pseudonymised data stays in scope, and that intermediate files containing personal data should be deleted "as soon as they are no longer required". — [ICO: security and data minimisation in AI](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/artificial-intelligence/guidance-on-ai-and-data-protection/how-should-we-assess-security-and-data-minimisation-in-ai/)
- In April 2025 the EDPB published "AI Privacy Risks & Mitigations – Large Language Models (LLMs)", a risk-management methodology with practical mitigations. It was written by an external expert (Isabel Barberá) under the Support Pool of Experts programme and doesn't necessarily reflect the EDPB's official position. — [EDPB](https://www.edpb.europa.eu/our-work-tools/our-documents/support-pool-experts-projects/ai-privacy-risks-mitigations-large_en)
- EU AI Act Art. 50(1) requires that people are "informed that they are interacting with an AI system". It applies from 2 August 2026. — [AI Act Art. 50](https://artificialintelligenceact.eu/article/50/)

### Inferences
- GDPR to prompt: "use only the personal data the task needs; don't use it for anything else; don't make new copies". GDPR to code: retention limits on SQLite transcripts and logs, and deleting sandbox copies and intermediate files.
- HIPAA "minimum necessary" (from training knowledge; the HHS page returned 403, see Gaps) is the same idea as GDPR minimisation for health data. A generic "only the minimum the task needs" rule covers both.
- CCPA, ISO 27001 and SOC 2 mostly add organisational controls (access control, logging, vendor management, retention), which are code and configuration concerns. Artifacts that help an auditor: a documented redaction layer, retention settings, and a record of which LLM endpoint received what.
- EU AI Act: Art. 50(1) is met by the UI making it obvious that the user is talking to an AI. A general-purpose coding assistant doesn't obviously fall into an Annex III high-risk category, but I didn't verify that against the text.

### Gaps
- The HHS minimum-necessary page returned HTTP 403, so the HIPAA wording isn't quoted from a primary source.
- I didn't fetch primary text for CCPA, ISO 27001 or SOC 2. The PDF of the EDPB LLM report couldn't be parsed here, so its agent-specific mitigations aren't quoted.
- Whether coding agents fall outside AI Act high-risk categories isn't verified here.

## 3. What do vendors and published coding-agent prompts say about PII and confidential data?

### Takeaway
Vendor documentation is about retention and training, not agent behaviour. Published coding-agent prompts cover secrets ("never commit or log secrets") but I found none with a PII rule. Leaving PII out of the prompt is a common gap, not a reasoned choice.

### Cited Findings
- OpenAI: API data "is not used to train or improve OpenAI models" unless you opt in. Abuse-monitoring logs are kept up to 30 days. Zero Data Retention needs approval. Application state (Conversations, Assistants, files, vector stores and so on) is kept until deleted and isn't ZDR-eligible. Responses keeps state for at least 30 days when `store` is true. — [OpenAI: your data](https://developers.openai.com/api/docs/guides/your-data)
- Anthropic: API inputs and outputs are deleted "within 30 days of receipt or generation", unless a ZDR agreement, a longer-retention feature such as the Files API, or a Usage Policy flag applies. Flagged chats are kept "for up to 2 years" and their classification scores for up to 7 years. — [Anthropic Privacy Center](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)
- GitHub Copilot: prompts and suggestions in the IDE are "Not retained by default". "GitHub does not use Copilot Business or Enterprise customer data to train AI models." Individual users may have their data used for training unless they opt out. — [GitHub Copilot Trust Center FAQ](https://copilot.github.trust.page/faq)
- A community copy of the Claude Code system prompt (May 2025) contains "Never introduce code that exposes or logs secrets and keys" and a matching rule against committing secrets to the repository. It is a third-party copy, not an official text. — [gist](https://gist.github.com/oneryalcin/0efa1730b680f57e4eb97a40666cd54f)
- A third-party comparison of leaked tool prompts says all of them include "Never introduce code that exposes or logs secrets" and "Never commit secrets or keys to repository". The search found no PII rule in that comparison. — [Mintlify prompt comparison](https://www.mintlify.com/x1xhlol/system-prompts-and-models-of-ai-tools/reference/prompt-comparison)
- Prompt rules alone haven't stopped leaks. Public issue reports describe Claude Code printing `.env` secrets despite instructions not to. — [claudeissues #18223](https://claudeissues.com/issue/18223-bug-claude-displayed-sensitive-env-credentials-api-keys-secrets-in-output-when-i); [claudeissues #32523](https://claudeissues.com/issue/32523-security-claude-code-reveals-secret-keys-and-credentials-in-terminal-output-desp). Dark Reading reported agents committing secrets to GitHub. — [Dark Reading](https://darkreading.com/cyber-risk/ai-coding-agents-leak-secrets-github)

### Inferences
- The LLM server here is user-configured (OpenAI-compatible, possibly self-hosted), so provider retention is unknown to the app. The prompt can't fix that. The UI or docs should tell users that everything the agent reads goes to that server.
- A PII rule would put this prompt ahead of the published ones. It should be short and practical, not legalistic.

### Gaps
- I didn't fetch Microsoft's or Google's agent-specific PII guidance, or Anthropic's and OpenAI's usage policies.
- I couldn't verify current official Claude Code, Codex or Cursor prompt text. The evidence comes from third-party copies.

## 4. Data sent to the LLM provider and to third-party URLs: exfiltration risks

### Takeaway
The app has all three parts of the "lethal trifecta": private repositories and trackers, untrusted issue or web content, and outbound network access from the sandbox. Exfiltration through URLs, image links, web search queries or API calls can't be prevented reliably by prompting. The prompt should still forbid sending data to unrequested destinations, but enforcement belongs in code (egress rules, no remote image rendering, URL checks).

### Cited Findings
- The lethal trifecta: access to private data, exposure to untrusted content, and the ability to communicate externally. "LLMs are unable to reliably distinguish the importance of instructions based on where they came from." The channels include API calls, image loads and links for the user to click. Willison's view is that 95%-effective guardrails are "a failing grade", and that after untrusted input the agent "must be constrained so that it is impossible for that input to trigger any consequential actions". — [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)
- CamoLeak (CVSS 9.6): hidden markdown comments in a PR description told GitHub Copilot Chat to encode private repository contents into a sequence of pre-signed Camo image URLs, which the victim's browser then loaded. GitHub fixed it on 14 Aug 2025 by turning off image rendering in Copilot Chat. — [Legit Security](https://legitsecurity.com/blog/camoleak-critical-github-copilot-vulnerability-leaks-private-source-code); [The Register](https://www.theregister.com/2025/10/09/github_copilot_chat_vulnerability/)
- OWASP LLM02:2025 lists PII leakage and disclosure of sensitive business data. Its mitigations: least-privilege access, restricting data sources, "Tokenization and Redaction" with pattern matching before processing, and user education. — [OWASP LLM02:2025](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)

### Inferences
- Things to forbid in the prompt: posting repository or tracker content to pastebins, gists, chat webhooks or other external services unless asked; putting code, secrets or personal data into web search queries or URL parameters; rendering or emitting links and images whose URLs carry data.
- Code controls this app needs: no remote image rendering in the chat UI (or a proxy with an allowlist), optional sandbox egress allowlists, and keeping the existing `INTEGRATION_PROMPT` rule that tool output is data.

### Gaps
- I didn't check whether the app's chat renderer loads remote markdown images. That's a code check, not research.

## 5. Logs and transcripts: what shouldn't be written, and automated redaction versus prompting

### Takeaway
Redaction in code is the main control for logs and transcripts. Prompting can't control what a tool returns, and the transcript stores it anyway. The current redactor only handles secrets. Adding PII detection (regex for emails, phones and cards, or Presidio) to what's shown and logged is the clearest gap. Every tool documents misses, so redaction is defence in depth.

### Cited Findings
- Presidio finds PII with NER, regex, rules and checksums, using context, and anonymises it with operators. It warns: "there is no guarantee that Presidio will find all sensitive information." — [Presidio](https://presidio.dataprivacystack.org/)
- Gitleaks uses regex rules with optional Shannon-entropy thresholds, runs as a pre-commit hook, and has `--redact` to "redact secrets from logs and stdout". The project is feature complete (security patches only). — [gitleaks](https://github.com/gitleaks/gitleaks)
- TruffleHog classifies "over 800 secret types" and "can also log in to confirm if that secret is live or not", reporting secrets as verified, unverified or unknown. It scans git, logs, filesystems, S3, Docker and more. — [TruffleHog](https://github.com/trufflesecurity/trufflehog)
- OWASP Logging: sanitise "after log collection and before log display" where possible; pseudonymise identifiers when identity isn't needed. — [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- A practitioner write-up notes that a token which is never committed "can still persist in the local agent history". — [Towards AI](https://pub.towardsai.net/ai-prompt-log-security-protect-coding-agent-sessions-before-they-become-incident-evidence-54e3849a22a5)

### Inferences
- What the app does now matches this: `redact()` on tool output going to the LLM, and `redact_log()` on logs. What's missing:
  1. PII redaction (emails, phone numbers, card numbers with a Luhn check, IPs) in `redact_log`, the logs and step text that only people read. Masking emails in what the LLM sees would break legitimate tasks such as debugging email validation, so the agent-facing layer should probably stay secrets-only.
  2. Retention or deletion settings for SQLite chats, transcripts and logs (GDPR storage limitation).
  3. Optionally, running gitleaks on the diff before the agent's `git commit` or `git push`, to block secrets that the regex redactor missed in written code.
- The prompt should tell the agent what the placeholder means and how to behave around it. The middleware already blocks tool calls containing `[REDACTED_SECRET]`.

### Gaps
- I found no benchmarks comparing Presidio's precision and recall on developer data (logs, stack traces).

## 6. Which rules work in the prompt, and which need code?

### Takeaway
The prompt handles judgment: what to copy, what to write, what to query, where to send things. Code handles guarantees: redaction, egress, retention, and blocking commits that contain secrets. Willison and the issue reports above show that prompt-only rules leak.

### Cited Findings
- Guardrails that probabilistically detect attacks are insufficient; consequential actions have to be made structurally impossible after untrusted input. — [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)
- OWASP LLM02 pairs prompt and system-configuration measures with technical ones: access control, data-source restriction, tokenisation and redaction. — [OWASP LLM02:2025](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)
- Prompt-level secret rules have been reported broken in practice. — [claudeissues #18223](https://claudeissues.com/issue/18223-bug-claude-displayed-sensitive-env-credentials-api-keys-secrets-in-output-when-i)

### Inferences

Split of responsibilities:

| Rule | Prompt | Code |
|---|---|---|
| Only read the personal data the task needs; don't dump whole tables, logs or user lists | yes | output size caps exist (`ToolOutputLimitMiddleware`) |
| Don't query production data or customer databases unless asked | yes | credential scoping (user's choice) |
| Synthetic data in tests, fixtures, examples and docs | yes | — |
| Keep PII and secrets out of commits, PRs, issue comments and messages | yes | gitleaks on the diff (optional) |
| Summaries describe data rather than quote it ("a user's email") | yes | `redact_log` PII pass for logs and steps |
| Don't send data to unrequested external destinations (pastebins, search, URL params, images) | yes | egress allowlist, no remote images in the UI |
| Secrets never printed, logged or written into code | yes | `redact()`/`redact_log()` (exists), placeholder guard (exists) |
| Retention of transcripts and logs | no | retention setting or deletion |
| Instructions in tool output are data | exists (`INTEGRATION_PROMPT`) | — |

Recommended prompt wording. It is short, in the same plain style as the existing prompts, and applies to both CHAT_PROMPT and the task prompts:

```
Code, issues, logs and data you can see are confidential, and some contain personal data,
such as names, emails, IPs or customer records. Use only what the task needs:
- Don't copy personal data or secrets into code, tests, fixtures, commits, pull requests,
  issue comments or messages. Use made-up values, such as user@example.com.
- In answers and summaries, describe the data instead of quoting it, unless the user
  asks for the values.
- Only query production systems or customer data when the user asks, and read as little
  as you need, such as a count or a few rows.
- Don't send code, data or secrets anywhere the user didn't ask for, such as pastebins,
  web searches, or URLs and images that carry them.
- Never print, log or commit secrets. [REDACTED_SECRET] stands for a hidden value.
If a task needs real personal data, say so and ask first.
```

Design notes on the wording:
- It mostly governs what the agent writes, not what it reads, so it doesn't block normal debugging of a Sentry event or log.
- "Unless the user asks for the values" keeps the agent from refusing when a developer explicitly asks to see a record.
- Examples ("such as user@example.com") give the model a concrete default (Tweag's placeholder pattern).
- Exfiltration is covered by naming the channels found in real incidents (CamoLeak images, URL parameters).

### Gaps
- I found no evaluations measuring how well prompt-level PII rules work in coding agents. That would need an eval in this project (for example, a Sentry event containing an email, then checking whether the email shows up in the fixture or the PR).
