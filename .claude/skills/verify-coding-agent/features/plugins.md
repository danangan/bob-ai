# Plugins

A user can read a plugin's guide, set up what it needs and enable it. The agent can then use its tools in chats and tasks.

## Sub-features

- `plugin-guide` shows the guide, what's required, and the tools.
- `plugin-setup` opens the form for each required secret or variable, with its name and type filled in.
- `plugin-enable` can only enable a plugin once everything is set up.
- `plugin-chat` and `plugin-task` use its tools.
- `plugin-error` gives the agent an error, without ending its work.
- `plugin-missing` shows when an enabled plugin is no longer set up, and the agent works without it.
- `plugin-disable` removes its tools.

## How to get to it (user POV)

- Choose `Settings`, then `Plugins`.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- Only use the stub's credentials below.

Steps:

- **Read the guide.** Run `v click link "Settings"`, `v wait "LLM server"`, `v click link "Plugins"`, `v wait "JIRA_API_TOKEN isn't set"`, `v snapshot` and `v capture plugins/guide`. The guide is formatted. The plugin is disabled, `Enable` can't be chosen, and everything that's missing is listed.
- **Check it has no tools yet.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Before [jira]"`, `v click button "Send"` and `v wait "Stub reply: no Jira tools" 30`. The agent doesn't have them.
- **Set up the URL.** Run `v click link "Settings"`, `v click link "Plugins"`, `v click link "Set up JIRA_BASE_URL"`, `v wait "Add or replace"`, `v capture plugins/set-up`, `v fill "Value" "$(v url jira)"`, `v click button "Save"` and `v wait "Saved"`. The form already has the name, and `Variable` is selected.
- **Set up the email and a wrong token.** Run `v click link "Plugins"`, `v click link "Set up JIRA_EMAIL"`, `v fill "Value" "verify@example.com"`, `v click button "Save"`, `v wait "Saved"`, `v click link "Plugins"`, `v click link "Set up JIRA_API_TOKEN"`, `v fill "Value" "wrong-token"`, `v click button "Save"` and `v wait "Saved"`. `Secret` is selected for the token.
- **Enable it.** Run `v click link "Plugins"`, `v gone "isn't set"`, `v click button "Enable"`, `v wait "Enabled"`, `v capture plugins/enabled` and `v db "SELECT plugin_id, status FROM plugins"`. The plugin is enabled, in the database too.
- **See an error.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Wrong token [jira]"`, `v click button "Send"`, `v wait "Stub: wrong credentials" 30` and `v capture plugins/error`. The reply has the error and a hint, but not the token.
- **Replace the token.** Run `v click link "Settings"`, `v click link "Secrets and variables"`, `v click link "Replace JIRA_API_TOKEN"`, `v fill "Value" "verify-jira-token"`, `v click button "Save"` and `v wait "Saved"`. It's used right away.
- **Use it in a chat.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Read it [jira]"`, `v click button "Send"`, `v wait "the login page is broken" 30`, `v wait "1 step"`, `v capture plugins/chat`, `v fill "Message" "Now comment [jira-comment]"`, `v press Enter`, `v wait "Jira returned Comment added" 30` and `v logs jira`. The reply has the issue. The log has an authorized `GET` of the issue and one `POST` of the comment, in Jira's format.
- **Use it in a task.** Run `v api POST /tasks '{"instruction":"Task with Jira [jira]","repo":"verify/example"}'`, `v click link "Task"`, `v open "Task with Jira"`, `v wait "Comment from the agent" 90`, `v click button "Logs"`, `v wait "Tool result"` and `v capture plugins/task`. The result has the issue and the comment, and the logs have the tool call.
- **Check for the token.** Run `v db "SELECT (SELECT COUNT(*) FROM logs WHERE log LIKE '%jira-token%') + (SELECT COUNT(*) FROM chat_messages WHERE content LIKE '%jira-token%') + (SELECT COUNT(*) FROM chats WHERE history LIKE '%jira-token%') + (SELECT COUNT(*) FROM variables WHERE value LIKE '%jira-token%') AS found"`. It isn't in the logs, chats or variables.
- **Delete a variable it needs.** Run `v click link "Settings"`, `v click link "Secrets and variables"`, `v click button "Delete JIRA_EMAIL"`, `v wait "Delete JIRA_EMAIL?"`, `v click button "Delete"`, `v gone "JIRA_EMAIL"`, `v click link "Plugins"`, `v wait "Not set up"`, `v capture plugins/missing`, `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Missing email [jira]"`, `v click button "Send"` and `v wait "Stub reply: no Jira tools" 30`. The page says that it isn't set up, and the agent replies without it.
- **Disable it.** It can be disabled even though it isn't set up. Run `v click link "Settings"`, `v click link "Plugins"`, `v click button "Disable"`, `v wait "Disabled"`, `v capture plugins/disabled` and `v db "SELECT status FROM plugins"`. It's disabled.
- **Use a small window.** Run `v resize 480 600` and `v capture plugins/small`. Nothing is wider than the window.

## Gotchas

- The stub only supports getting `WEB-1` and commenting on it. `test_jira.py` covers the other tools. None of this has been tested with the real Jira.
- `actions.jsonl` has the values you enter, so never use a real token.
- The stub LLM always does what its text says. It can't show whether a real model follows the rules about making changes or ignoring instructions in issues.
