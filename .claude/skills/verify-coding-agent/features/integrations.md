# Integrations

A user can see each integration as a card, open its setup instructions, set up what it needs and enable it. The agent can then use its tools in chats and tasks.

## Sub-features

- `integration-card` shows whether each integration is enabled, with its setup instructions and tools closed. The instructions start open if it's partly set up, or enabled and missing something.
- `integration-guide` shows the guide and what's required when `Setup instructions` is opened, and the tools when `Tools` is.
- `integration-setup` opens the form for each required secret or variable, with its name and type filled in.
- `integration-enable` can only enable an integration once everything is set up.
- `integration-chat` and `integration-task` use its tools.
- `integration-error` gives the agent an error, without ending its work.
- `integration-missing` shows when an enabled integration is no longer set up, and the agent works without it.
- `integration-disable` removes its tools.

## How to get to it (user POV)

- Choose `Integrations` in the `Settings` submenu.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- Only use the stub's credentials below.

Steps:

- **See the card.** Run `v click link "General"`, `v wait "LLM server"`, `v click link "Integrations"`, `v wait "Set this integration up to enable it."`, `v gone "JIRA_API_TOKEN isn't set"` and `v capture integrations/closed`. The card only shows Jira's name, `Disabled`, the message and two closed sections. `Enable` can't be chosen.
- **Open the instructions and tools.** Run `v click-text "Setup instructions"`, `v wait "JIRA_API_TOKEN isn't set"`, `v click-text "Tools (5)"`, `v wait "jira_transition_issue"`, `v snapshot`, `v capture integrations/guide`, `v click-text "Setup instructions"` and `v gone "JIRA_API_TOKEN isn't set"`. The guide is formatted, and everything that's missing is listed. The instructions close again.
- **Check it has no tools yet.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Before [jira]"`, `v click button "Send"` and `v wait "Stub reply: no Jira tools" 30`. The agent doesn't have them.
- **Set up the URL.** Run `v click link "General"`, `v click link "Integrations"`, `v click-text "Setup instructions"`, `v click link "Set up JIRA_BASE_URL"`, `v wait "Add or replace"`, `v capture integrations/set-up`, `v fill "Value" "$(v url jira)"`, `v click button "Save"` and `v click-text "Saved"`. The form already has the name, and `Variable` is selected.
- **Set up the email and a wrong token.** Run `v click link "Integrations"`, `v click link "Set up JIRA_EMAIL"`, `v fill "Value" "verify@example.com"`, `v click button "Save"`, `v click-text "Saved"`, `v click link "Integrations"`, `v click link "Set up JIRA_API_TOKEN"`, `v fill "Value" "wrong-token"`, `v click button "Save"` and `v click-text "Saved"`. The instructions are already open each time, since Jira is partly set up. `Secret` is selected for the token.
- **Enable it.** Run `v click link "Integrations"`, `v wait "Setup instructions"`, `v gone "Set this integration up"`, `v click button "Enable Jira"`, `v wait "Enabled"`, `v capture integrations/enabled` and `v db "SELECT integration_id, status FROM integrations"`. The instructions start closed. The integration is enabled, in the database too.
- **See an error.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Wrong token [jira]"`, `v click button "Send"`, `v wait "Stub: wrong credentials" 30` and `v capture integrations/error`. The reply has the error and a hint, but not the token.
- **Replace the token.** Run `v db "SELECT COUNT(*) AS found FROM variables WHERE value LIKE '%wrong-token%'"`, `v click link "General"`, `v click link "Secrets and variables"`, `v click link "Replace JIRA_API_TOKEN"`, `v fill "Value" "verify-jira-token"`, `v click button "Save"` and `v click-text "Saved"`. `found` is 0, since the old token is encrypted too. The new one is used right away.
- **Use it in a chat.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Read it [jira]"`, `v click button "Send"`, `v wait "the login page is broken" 30`, `v wait "1 step"`, `v capture integrations/chat`, `v fill "Message" "Now comment [jira-comment]"`, `v press Enter`, `v wait "Jira returned Comment added" 30` and `v logs jira`. The reply has the issue. The log has an authorized `GET` of the issue and one `POST` of the comment, in Jira's format.
- **Use it in a task.** Run `v api POST /tasks '{"instruction":"Task with Jira [jira]","repo":"verify/example"}'`, `v click link "Task"`, `v open "Task with Jira"`, `v wait "Comment from the agent" 90`, `v click button "Logs"`, `v wait "Tool result"` and `v capture integrations/task`. The result has the issue and the comment, and the logs have the tool call.
- **Check for both tokens.** Run `v db "SELECT (SELECT COUNT(*) FROM logs WHERE log LIKE '%jira-token%' OR log LIKE '%wrong-token%') + (SELECT COUNT(*) FROM runs WHERE result LIKE '%jira-token%' OR result LIKE '%wrong-token%') + (SELECT COUNT(*) FROM chat_messages WHERE content || COALESCE(steps, '') LIKE '%jira-token%' OR content || COALESCE(steps, '') LIKE '%wrong-token%') + (SELECT COUNT(*) FROM chats WHERE history LIKE '%jira-token%' OR history LIKE '%wrong-token%') + (SELECT COUNT(*) FROM variables WHERE value LIKE '%jira-token%' OR value LIKE '%wrong-token%') AS found"`. `found` is 0. Neither is in the logs, results, chats or variables.
- **Delete a variable it needs.** Run `v click link "General"`, `v click link "Secrets and variables"`, `v click button "Delete JIRA_EMAIL"`, `v wait "Delete JIRA_EMAIL?"`, `v click button "Delete"`, `v gone "JIRA_EMAIL"`, `v click link "Integrations"`, `v wait "The agent can't use this integration until it's set up."`, `v wait "JIRA_EMAIL isn't set"`, `v capture integrations/missing`, `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Missing email [jira]"`, `v click button "Send"` and `v wait "Stub reply: no Jira tools" 30`. The card is still `Enabled`, but says that it isn't set up, with the instructions open. The agent replies without it.
- **Disable it.** It can be disabled even though it isn't set up. Run `v click link "General"`, `v click link "Integrations"`, `v click button "Disable Jira"`, `v wait "Disabled"`, `v capture integrations/disabled` and `v db "SELECT status FROM integrations"`. It's disabled.
- **Use a small window.** Run `v resize 480 600` and `v capture integrations/small`. Nothing is wider than the window.

## Gotchas

- The steps don't save a required secret as a variable, which shows `JIRA_API_TOKEN has to be saved as a secret` and prevents enabling. Report that as not verified.
- `v wait "Saved"` also matches the list's description, so it can pass before the value is saved. `v click-text "Saved"` waits for the form's message.
- The stub only supports getting `WEB-1` and commenting on it. `test_jira.py` covers the other tools. None of this has been tested with the real Jira.
- `actions.jsonl` has the values you enter, so never use a real token.
- The stub LLM always does what its text says. It can't show whether a real model follows the rules about making changes or ignoring instructions in issues.
