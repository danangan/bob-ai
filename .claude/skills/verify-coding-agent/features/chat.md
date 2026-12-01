# Chat

A user can chat with the agent, see the tools it used and any failures, and reopen or delete the chat.

## Sub-features

- `chat-create` starts a chat without a repository.
- `chat-model` uses the chosen model, and shows it in the chat.
- `chat-tool` shows a reply and its tool steps.
- `chat-follow-up` sends another message in the same chat.
- `chat-fail` shows why a reply failed.
- `chat-history` reopens a saved chat.
- `chat-delete` deletes a chat after confirmation.

## How to get to it (user POV)

- Choose `New chat` in the sidebar, then choose `Send` or press Enter.
- Choose a chat under `Recent chats` in the sidebar.
- Choose `History`, `Chat`, then a chat.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).

Steps:

- **Open a new chat.** Choose `New chat`. Run `v click link "New chat"` and `v wait "verify-model (default)"`. The default model is selected.
- **Send with the button.** Choose another model, enter a message and choose `Send`. Run `v click combobox "Model"`, `v click option "verify-model-2"`, `v fill "Message" "Work this out [calc]"`, `v capture chat/before` and `v click button "Send"`. The chat opens.
- **Check the reply and tool.** Wait for the reply. Run `v wait "Stub reply: calculator returned 42" 30`, `v wait "verify-model-2"`, `v click-text "1 step"`, `v wait "calculator 6*7"`, `v capture chat/reply` and `v db "SELECT model FROM chats"`. The page shows the model, the calculator's result and one step. `model` is `verify-model-2`.
- **Send with Enter.** Enter a follow-up message and press Enter. Run `v fill "Message" "And a plain one"`, `v press Enter`, `v wait "Stub reply: ok" 30` and `v capture chat/follow-up`. Both replies are in the chat.
- **Show a failure.** Send a message that fails. Run `v fill "Message" "Now break [fail]"`, `v press Enter`, `v wait "Stub LLM failure" 30` and `v capture chat/failed`. The error replaces the third reply.
- **Check the saved data.** Run `v db "SELECT role, content, status, steps FROM chat_messages ORDER BY id"` and `v logs llm`. The database has six messages. The assistant's statuses are `success`, `success` and `failed`, and only the first reply has a step. The log has two `calc` requests, one `plain` and one `fail`, all with `verify-model-2`.
- **Reopen from history.** Choose `History`, `Chat`, then the chat. Run `v click link "Chat"`, `v open "Work this out [calc]"`, `v wait "Stub reply: calculator returned 42"` and `v capture chat/history`. The saved messages are shown.
- **Reopen from recent chats.** Open a new chat, then the recent one. Run `v click link "New chat"`, `v click link "Work this out [calc]"` and `v wait "Stub reply: calculator returned 42"`. The same chat opens.
- **Delete it.** Choose `Delete`, then confirm. Run `v click button "Delete"`, `v wait "Delete this chat?"`, `v capture chat/delete-confirm`, `v click button "Delete"` and `v wait "Choose a repository to let the agent work on it"`. The new chat page opens.
- **Check it was deleted.** Open the history. Run `v click link "Chat"`, `v wait "No chats yet."`, `v capture chat/deleted` and `v db "SELECT (SELECT COUNT(*) FROM chats) AS chats, (SELECT COUNT(*) FROM chat_messages) AS messages"`. The history is empty and both counts are 0.

## Gotchas

- `Send` is disabled during a reply. Wait for it before sending another message.
- `Delete` is disabled while the agent is working on a reply.
- The confirmation's `Delete` button has the same name as the one that opens it. Wait for the question before choosing it.
- A repository can't be chosen in the form, because GitHub isn't set up. Report that path as not verified.
- A reply on the page doesn't prove that the tool ran. Also check its step and the two `calc` requests.
