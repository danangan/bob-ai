# Menu

A user can start a chat or task, and open the history, skills and settings.

## Sub-features

- `menu-links` opens each page and shows which one is open.
- `menu-history` opens and closes the `History` submenu.
- `menu-settings` opens each settings page from the `Settings` submenu, without tabs.
- `menu-recent` shows the 5 latest chats and tasks, highlights the open one, and opens and closes each list.
- `menu-small` keeps the menu usable in a small window.

## How to get to it (user POV)

- Use the menu at the top of the sidebar. It has `New chat`, `New task`, `History` (with `Chat` and `Task`), `Skills` and `Settings` (with `General`, `Integrations` and `Secrets and variables`), in that order.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).

Steps:

- **Check the order.** Run `v snapshot` and `v capture menu/start`. The menu is in the order above, and both submenus are open.
- **Open the chat history.** Choose `Chat`. Run `v click link "Chat"`, `v wait "No chats yet."` and `v capture menu/chat`. `Chat` is highlighted.
- **Open the task history.** Choose `Task`. Run `v click link "Task"`, `v wait "No tasks yet."` and `v capture menu/task`. Only `Task` is highlighted.
- **Close the submenu.** Choose `History`. Run `v click button "History"`, `v snapshot` and `v capture menu/closed`. `Chat` and `Task` are hidden, the page doesn't change, and `History` is highlighted.
- **Open it from the keyboard.** `History` still has the focus, so press Enter. Run `v press Enter`, `v click link "Chat"` and `v wait "No chats yet."`. The submenu opens, and its links work.
- **Open the other pages.** Choose each one. Run `v click link "New chat"`, `v wait "What can I help with?"`, `v click link "New task"`, `v wait "Task options"`, `v click link "Skills"`, `v wait "No skills yet."`, `v capture menu/skills`, `v click link "General"`, `v wait "LLM server"` and `v capture menu/settings`. Each page opens, and `General` is highlighted.
- **Open every settings page.** Run `v click link "Integrations"`, `v wait "Setup instructions"`, `v capture menu/integrations`, `v click link "Secrets and variables"`, `v wait "No secrets yet."`, `v snapshot` and `v capture menu/variables`. Each page's heading is its name. Only its link is highlighted, and there are no tabs.
- **Follow a link from an integration.** Run `v click link "Integrations"`, `v click-text "Setup instructions"`, `v click link "Set up JIRA_EMAIL"`, `v wait "Add or replace"` and `v capture menu/set-up`. The form has the name, and `Secrets and variables` is highlighted.
- **Close the settings submenu.** Run `v click button "Settings"`, `v snapshot`, `v capture menu/settings-closed`, `v click button "Settings"`, `v click link "General"` and `v wait "LLM server"`. When it's closed, its links are hidden, the page doesn't change, and `Settings` is highlighted. `History` stays open. It can be opened again.
- **Use the recent lists.** Run `v api POST /chats '{"message":"Talk about menus"}'`, `for i in 1 2 3 4 5 6; do v api POST /tasks "{\"instruction\":\"Recent job $i\",\"repo\":\"verify/example\",\"schedule\":\"0 9 15 * *\"}"; done`, `v click link "New task"`, `v wait "Recent job 6" 15`, `v wait "Recent job 2"`, `v gone "Recent job 1"`, `v click link "Talk about menus"`, `v wait "Stub reply: ok" 30`, `v click-text "Stub reply: ok"`, `v capture menu/recent`, `v click link "New task"`, `v click button "Recent chats"`, `v gone "Talk about menus"`, `v wait "Recent job 6"`, `v click button "Recent tasks"`, `v gone "Recent job 6"`, `v snapshot`, `v capture menu/recent-closed`, `v click button "Recent chats"`, `v wait "Talk about menus"`, `v click button "Recent tasks"`, `v wait "Recent job 6"`, `v click button "Recent chats"`, `v click button "Recent tasks"`, `v gone "Recent job 6"`, `v reload`, `v wait "Talk about menus"` and `v wait "Recent job 6"`. Only the latest 5 tasks are listed, and the open chat is highlighted. Each list closes and opens separately, and a reload opens both.
- **Use a small window.** Make the window as small as the app allows. Run `v resize 480 600`, `v capture menu/small`, `v click link "Task"` and `v wait "verify/example"`. `Chat` and `Task` are next to each other, and nothing is wider than the window. `Settings` is visible without scrolling, and the menu scrolls to show its links. **Check that in the screenshot**, since the commands scroll by themselves.

## Gotchas

- A link under the pointer looks different, which can hide its highlight. Click something else before the capture.
- The limit of 5 chats and an open task's highlight in the recent lists aren't covered.
- Use exact names. `Chat` and `Task` are links in the submenu, while `Recent chats` and `Recent tasks` are buttons that open and close those lists. A list with nothing in it isn't shown.
- Reloading the page opens both submenus and both recent lists again.
- Errors in the recent lists can't be caused here, so they aren't covered.
- Open the screenshots to check which item is highlighted.
