# Skills

A user can add skills from files or a public GitHub repository. The LLM finds them, and the user reviews them before they're saved. The agent uses the enabled ones when they fit. **Adding them from GitHub can't be completed in this setup, since it can't be reached.**

## Sub-features

- `skill-files` finds skills in local files, and says which files couldn't be used.
- `skill-review` shows, edits and discards them. Nothing is saved until the user chooses to.
- `skill-replace` only replaces a saved skill if the user selects it.
- `skill-use` gives the agent the enabled skills, in chats and tasks.
- `skill-disable` and `skill-delete` stop the agent from using one.
- `skill-github` finds skills in a public repository, folder or file.

## How to get to it (user POV)

- Choose `Skills` in the sidebar, below `History`.

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- The files are in [fixtures](../fixtures/).
- For `skill-github`, access to GitHub. **This isn't available.**

Steps:

- **Open the page.** Run `v click link "Skills"`, `v wait "No skills yet."` and `v capture skills/empty`. `Local files` is selected.
- **Find skills, then discard them.** Run `v upload "Files" skills.md empty.md`, `v click button "Find skills"`, `v wait "Review 2 skills" 30`, `v wait "empty.md: it's empty"`, `v capture skills/review`, `v api GET /skills`, `v click button "Discard"`, `v wait "Add skills"` and `v api GET /skills`. Both skills can be edited, and the empty file is listed as not used. Nothing is saved, before or after discarding them.
- **Save them, with an edit.** Run `v upload "Files" skills.md`, `v click button "Find skills"`, `v wait "Review 2 skills" 30`, `v click checkbox "Save write-docs"`, `v wait "Save 1 skill"`, `v fill "Instructions" "Check the tests first"`, `v capture skills/edited`, `v click button "Save 1 skill"`, `v wait "Use it for review-code"`, `v capture skills/saved` and `v db "SELECT name, content, source, enabled FROM skills"`. Only `review-code` is saved. It has the edited instructions, and it's enabled.
- **Use it in a chat.** Run `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Review this [skill]"`, `v click button "Send"`, `v wait "Check the tests first" 30`, `v wait "1 step"` and `v capture skills/chat`. The agent gets the edited instructions.
- **Use it in a task.** Run `v api POST /tasks '{"instruction":"Task with a skill [skill]","system_prompt":"You help with code."}'`, `v click link "Task"`, `v open "Task with a skill"`, `v wait "Check the tests first" 90`, `v db "SELECT json_extract(log, '$.content') LIKE '%- review-code: Use it for review-code%' AS listed, json_extract(log, '$.content') LIKE '%Check the tests first%' AS has_instructions FROM logs WHERE json_extract(log, '$.type') = 'system'"` and `v capture skills/task`. `listed` is 1 and `has_instructions` is 0, since the agent only gets those with `use_skill`.
- **Don't replace it by accident.** This file has a skill with the same name. Run `v click link "Skills"`, `v upload "Files" skills-changed.txt`, `v click button "Find skills"`, `v wait "Saving this replaces the skill with the same name." 30`, `v wait "Save 0 skills"` and `v capture skills/replace`. It isn't selected, so it can't be saved yet.
- **Replace it.** Run `v click checkbox "Save review-code"`, `v click button "Save 1 skill"`, `v wait "Add skills"` and `v db "SELECT name, content, source FROM skills"`. There's still one skill. Its instructions and source are from the new file.
- **Disable it.** Run `v click button "Disable review-code"`, `v wait "Disabled"`, `v capture skills/disabled`, `v click link "New chat"`, `v wait "verify-model (default)"`, `v fill "Message" "Review again [skill]"`, `v click button "Send"` and `v wait "Stub reply: no skills" 30`. The agent doesn't get it.
- **See when there are none.** Run `v click link "Skills"`, `v upload "Files" no-skills.md`, `v click button "Find skills"`, `v wait "The LLM didn't find any skills." 30`, `v capture skills/none` and `v click button "Back"`. There's nothing to save.
- **See an error.** The only file is empty. Run `v upload "Files" empty.md`, `v click button "Find skills"` and `v wait "empty.md: it's empty" 30`. The file can be changed and tried again.
- **Delete it.** Run `v click button "Delete review-code"`, `v wait "Delete review-code?"`, `v click button "Delete"`, `v wait "No skills yet."` and `v db "SELECT COUNT(*) AS skills FROM skills"`. There are none.
- **Reject other sites.** Run `v click button "GitHub"`, `v fill "Public repository, folder or file" "https://example.com/owner/repo"`, `v click button "Find skills"`, `v wait "Enter the URL of a public GitHub repository"` and `v capture skills/github`. It says which URLs can be used.
- **Use a small window.** Run `v resize 480 600`, `v capture skills/small` and `v resize 1200 800`. Nothing is wider than the window.
- **Use GitHub.** Run `v fill "Public repository, folder or file" "https://github.com/owner/repo"`, `v click button "Find skills"`, `v wait "Could not reach GitHub" 90`, `v capture skills/github-blocked` and `v wait "Discard"`. Here, the page says that GitHub can't be reached. With access to GitHub, use a real repository and skip that check: the skills can then be reviewed. **Here, the last command fails, because there's nothing to review.** Stop, and report `skill-github` as failed.

## Gotchas

- `Review` is also in the titles of earlier chats, which are in the sidebar. To check for a review, wait for `Discard`, or for its title with the number of skills.
- The stub finds skills with a pattern. It can't show how well a real model finds them, whether it keeps all of their instructions, or whether it ignores instructions in a file.
- `test_skills_github.py` covers GitHub URLs, archives, links and limits, using made-up archives.
- Only the text of each file is used. Scripts and other files that a skill mentions aren't added.
- Leaving the page during extraction or review loses the results.
