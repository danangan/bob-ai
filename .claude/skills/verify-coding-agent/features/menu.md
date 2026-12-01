# Menu

A user can start a chat or task, open the chat or task history from the `History` submenu, and open the settings.

## Sub-features

- `menu-links` opens each page and shows which one is open.
- `menu-history` opens and closes the `History` submenu.
- `menu-small` keeps the menu usable in a small window.

## How to get to it (user POV)

- Use the menu at the top of the sidebar. It has `New chat`, `New task`, `History` (with `Chat` and `Task`), `Skills` and `Settings`, in that order.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).

Steps:

- **Check the order.** Run `v snapshot` and `v capture menu/start`. The menu is in the order above, and the submenu is open.
- **Open the chat history.** Choose `Chat`. Run `v click link "Chat"`, `v wait "No chats yet."` and `v capture menu/chat`. `Chat` is highlighted.
- **Open the task history.** Choose `Task`. Run `v click link "Task"`, `v wait "No tasks yet."` and `v capture menu/task`. Only `Task` is highlighted.
- **Close the submenu.** Choose `History`. Run `v click button "History"`, `v snapshot` and `v capture menu/closed`. `Chat` and `Task` are hidden, the page doesn't change, and `History` is highlighted.
- **Open it from the keyboard.** `History` still has the focus, so press Enter. Run `v press Enter`, `v click link "Chat"` and `v wait "No chats yet."`. The submenu opens, and its links work.
- **Open the other pages.** Choose each one. Run `v click link "New chat"`, `v wait "What can I help with?"`, `v click link "New task"`, `v wait "Task options"`, `v click link "Skills"`, `v wait "No skills yet."`, `v capture menu/skills`, `v click link "Settings"`, `v wait "LLM server"` and `v capture menu/settings`. Each page opens, and `Settings` is highlighted.
- **Use a small window.** Make the window as small as the app allows. Run `v resize 480 600`, `v capture menu/small`, `v click link "Task"` and `v wait "No tasks yet."`. `Chat` and `Task` are next to each other, and nothing is wider than the window.

## Gotchas

- Use exact names. `Chat` and `Task` are links in the submenu, while `Recent chats` and `Recent tasks` are buttons that open and close those lists.
- Reloading the page opens the submenu again.
- Open the screenshots to check which item is highlighted.
