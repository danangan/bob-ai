# Desktop coding agent UI: best products and review of this app

Updated 2026-12-02 against commit db54c7e: implemented items removed.

Research date: 2 December 2026. Reviewed against commit `a2b6483`, with no changes in `ui/src`.

Labels: cited findings come from the linked source. **Observed** means seen in a named screenshot or local file. **Calculated** means worked out from the CSS. **Judgement** is mine. Dates are publication or release dates. "Undated" means I checked an undated page on 1–2 December 2026.

Source limits: pages were read through a fetch tool that summarises them, so check exact quotes before publishing them. I read product descriptions, not the products themselves. HIG links go to Apple's public page data, because the normal pages need JavaScript.

## 1. How do leading products handle the UI?

### Takeaway
What sets the best products apart is how they handle work, not how they decorate it. They keep live work easy to find, show what needs attention, reveal detail when asked, and put reviewable output next to the conversation. Quiet surfaces support this.

### Cited Findings

**Navigation and where controls go**
- Claude Code desktop (14 Apr 2026) lists active and recent sessions together. They can be filtered by status, project or environment, or grouped by project. A session can archive itself when its PR merges or closes. [Anthropic](https://claude.com/blog/claude-code-desktop-redesign)
- Claude's current docs (undated) put environment, folder, model and permission controls in a row under the prompt. Cmd+N starts a session, Esc stops a response and Cmd+/ lists shortcuts. An OS notification appears when an unwatched session finishes. [Claude docs](https://code.claude.com/docs/en/desktop)
- OpenAI's Codex app launched 2 Feb 2026 with threads grouped by project, diff comments in the thread, a skills screen and a review queue for automation results. [OpenAI](https://openai.com/index/introducing-the-codex-app/)
- Cursor 3 (2 Apr 2026) puts local and cloud agents in one sidebar. It aims to show agent work at a higher level, with detail available. [Cursor](https://cursor.com/blog/cursor-3)
- **The name has changed:** the official product page now says "Cursor is now Grok Build" and lists version 2.0.5 (30 Nov 2026). It shows activity summarised as files explored and searches run. [Grok Build](https://grok.com/product/build). [Cursor's changelog](https://cursor.com/changelog) has the same banner, but its older entries still say Cursor. Treat the Cursor 3 evidence as April 2026, not a description of Grok Build 2.0.
- Zed (22 Apr 2026) made its threads sidebar the main way to navigate, and moved it next to the agent panel by default. Existing users opt in. [Zed blog](https://zed.dev/blog/parallel-agents). Its docs (undated) group threads by project, each with a title, status and agent. [Zed docs](https://zed.dev/docs/ai/parallel-agents.md)

**Progress, status and results**
- Claude's April post announced Verbose, Normal and Summary views. [Post](https://claude.com/blog/claude-code-desktop-redesign). **This has since changed:** the docs list Normal (tool calls collapsed into summaries), Thinking and Verbose, and say Summary was removed. [Docs](https://code.claude.com/docs/en/desktop)
- In the same docs, side cards show the environment, changes, background tasks and context use. Line counts open the diff, and the Changes card shows PR and CI status. [Docs](https://code.claude.com/docs/en/desktop)
- Devin replaced the vague step "Deciding action" with what it's doing (19 Oct 2026). Activity gained search, filters and a details drawer (26 Oct). A live task list filters Activity (28 Oct). An output rail lists PRs, changes, previews and plans (13 Nov). [Devin release notes](https://docs.devin.ai/release-notes/2026.md)
- Devin groups its sidebar into Working, Ready, Blocked and Inactive (25 Sep 2026), and uses the same markers in its command palette (30 Sep). [Devin](https://docs.devin.ai/release-notes/2026.md)
- GitHub's agents tab (26 Jan 2026) groups similar tool calls, previews output inline and gives each tool an icon. It also shows Bash commands, diffs and a one-click PR link. [GitHub](https://github.blog/changelog/2026-01-26-introducing-the-agents-tab-in-your-repository)
- GitHub later added setup start and finish updates. Subagents are collapsed by default, with a live summary (19 Mar 2026). [GitHub](https://github.blog/changelog/2026-03-19-more-visibility-into-copilot-coding-agent-sessions/)
- Warp gives each state a shape and a color: clock for in progress, check for done, triangle for error, and stop symbols for cancelled (gray) and blocked (yellow). A separate dot means unread. Compact is the default density, and expanded rows can add branch, diff and PR data. One caption calls the progress icon a moon instead of a clock (undated). [Warp docs](https://docs.warp.dev/terminal/windows/vertical-tabs.md)

**Type, color, density, surfaces and icons**
- Linear (12 Mar 2026) dimmed its sidebar, reduced and shrank icons, removed colored team icon backgrounds, softened and reduced separators, and kept its density. It moved from a cool blue-ish hue to a warmer, less saturated gray. Its principles are "Don't compete for attention you haven't earned" and "Structure should be felt not seen". [Linear](https://linear.app/now/behind-the-latest-design-refresh)
- Linear's earlier system (28 Mar 2024) used perceptual LCH colors. Three inputs (base, accent and contrast) replaced 98 theme variables. It used Inter Display for headings and Inter for body text, and aligned sidebar labels, icons and buttons. This is older background, not a late-2026 spec. [Linear](https://linear.app/now/how-we-redesigned-the-linear-ui)
- Codex settings (undated) let people change the base theme, the accent, background and foreground colors, and the UI and code fonts. Themes can be shared. Cmd+, opens settings. [OpenAI docs](https://learn.chatgpt.com/docs/reference/settings.md)
- Devin changed primary buttons from blue to neutral (11 Sep 2026), introduced Devin Mono for code and terminals (30 Sep), and added transcript and editor font settings (9 Oct). Security findings first gained severity names beside icons (4 Nov), then C/H/M/L letter badges replaced the icons (11 Nov). [Devin](https://docs.devin.ai/release-notes/2026.md)
- The new Raycast (14 May 2026) uses Liquid Glass to support its launcher, and reorganised settings for consistency. [Raycast](https://www.raycast.com/blog/the-new-raycast.md)
- Raycast combines web views with native windows. Settings, popovers and tooltips are native windows. Most controls don't highlight on hover, interactive controls avoid `cursor: pointer`, and the team worked to remove flicker. [Technical article, 14 May 2026](https://www.raycast.com/blog/a-technical-deep-dive-into-the-new-raycast.md)

**Setup, empty states, accessibility and motion**
- Devin replaced an empty security page with a four-step setup checklist. If the page's stats fail to load, it offers Retry instead of showing zero counts (both 30 Nov 2026). [Devin](https://docs.devin.ai/release-notes/2026.md)
- Devin's WCAG 2.1 AA accessibility pass covered labels, keyboard support and skip links (7 Aug 2026). It added a system option for high contrast (14 Aug), plus static or text alternatives to animation for reduced motion (26 Aug). [Devin](https://docs.devin.ai/release-notes/2026.md)

### Inferences
- **Judgement:** the useful pattern is a chain: *find the work, understand its state, check its output, then act*. This app covers finding and state in part. Evidence and next actions are its biggest gaps.
- **Judgement:** model and repository belong near the prompt because they're task choices. Account connections belong in settings. A permanent panel is only worth the space when it shows live progress, evidence or results.
- **Judgement:** custom themes aren't a priority. Accurate status and readable themes matter more than accent pickers.

### Gaps
- No source covered every product on every topic. I found no reliable, current specs for exact spacing, type scale or motion curves in Cursor or Grok Build, Claude, Codex, GitHub, Warp or Zed. I didn't estimate them from marketing images.
- Coverage of first-run setup and empty states is weak, apart from Devin. I didn't do a full brand-page comparison.
- Some long changelogs were cut off. If something isn't listed here, that doesn't mean the product lacks it.

## 2. What is standard, what sets products apart, and what is overused?

### Takeaway
Expandable tool activity, agent status and reviewable changes are recurring patterns. Specific status, trustworthy evidence and native behavior set products apart. Gradients, default component kits and some font choices have partial evidence of overuse, from web pages rather than desktop apps.

### Cited Findings
- **Recurring patterns:** session lists appear in [Claude](https://claude.com/blog/claude-code-desktop-redesign), [Cursor 3](https://cursor.com/blog/cursor-3) and [Zed](https://zed.dev/blog/parallel-agents). Summarised activity appears in [Claude](https://code.claude.com/docs/en/desktop), [GitHub](https://github.blog/changelog/2026-01-26-introducing-the-agents-tab-in-your-repository) and [Grok Build](https://grok.com/product/build). Diffs or changes appear in [Claude](https://code.claude.com/docs/en/desktop), [Codex](https://openai.com/index/introducing-the-codex-app/), [GitHub](https://github.blog/changelog/2026-01-26-introducing-the-agents-tab-in-your-repository) and [Cursor 3](https://cursor.com/blog/cursor-3).
- **Candidates for what sets products apart:** Cursor's [demos and screenshots for checking work](https://cursor.com/blog/cursor-3), Devin's [task list that filters Activity](https://docs.devin.ai/release-notes/2026.md), Warp's [separate marks for status and unread](https://docs.warp.dev/terminal/windows/vertical-tabs.md), and Raycast's [native windows](https://www.raycast.com/blog/a-technical-deep-dive-into-the-new-raycast.md).
- Adrian Krebs (20 Apr 2026) used DOM and CSS checks to score Show HN pages. The candidate patterns include gradients, glass effects, default shadcn/ui and some combinations that include Geist. He reports 22% with four or more patterns, 32% with two or three, and 46% with none or one. His manual check suggested "maybe 5-10%" false positives. [Original](https://www.adriankrebs.ch/blog/design-slop/)
- **The sample sizes conflict:** the original says about 1,400 in the introduction and 1,590 in the results. The three groups add up to 1,590. Gigazine (23 Apr 2026) describes a different result: 500 pages and 15 patterns. It reports gradients on 28%, unmodified shadcn/ui on 23.5%, glass effects on 17.1%, trendy fonts including Geist on 15.8%, and purple or indigo calls to action on 10.7%. [Gigazine](http://gigazine.net/gsc_news/en/20260423-design-slop). I couldn't reconcile them. Don't attach Gigazine's percentages to the 1,590-page sample.
- The patterns came from designers' opinions, and one pattern doesn't show a page was made with AI. [Krebs](https://www.adriankrebs.ch/blog/design-slop/)
- NN/g (20 Sep 2024) says sparkles are widely used for AI, but none of its participants linked the icon to AI. Its quantitative results had 107 participants. It suggests labels and established icons, but still accepts sparkles for AI features for now. [NN/g](https://nngroup.com/articles/ai-sparkles-icon-problem/)

### Inferences
- **Judgement:** "recurring" is well supported here. "Standard" for the whole market isn't, because I chose the products. "Sets apart" is my interpretation, not a claim that no other product has it.
- **Judgement:** Geist and shadcn/ui aren't faults, and replacing Geist wouldn't make the app distinctive. Better hierarchy and evidence would.
- **Judgement:** the labelled Sparkles icon for Skills isn't a usability failure. A book or instruction-sheet icon would describe reusable instructions better.
- **Judgement:** the centered logo with "What can I help with?" is generic. I found no reliable count of that layout in agent apps, so I don't call it overused.
- **Original direction (judgement): a work record.** Build the identity around *request → current work → evidence → outcome → next action*. Use quiet surfaces, plain text for people's words, and monospace only for code and machine values. Reserve blue for links, focus and selected controls, and save stronger status colors for work. Give states distinct shapes. Make results look like a clear receipt, not a set of nested chat cards. Don't reproduce another product's theme, icon set or exact layout.

### Gaps
- I found no study of overused looks in desktop coding agents. Show HN evidence can't show how common something is there, or prove that this UI looks AI-made.
- I found no evidence that Geist, blue, rounded corners or sidebars are harmful.

## 3. What do Apple's guidelines and WCAG 2.2 require?

### Takeaway
Use macOS conventions for settings, menus, sidebars, density and window states. Don't imitate glass in CSS. WCAG sets accessibility requirements, while the HIG is platform guidance. Apple's macOS 27 sidebar changes make copying macOS 26's floating sidebar a poor choice.

### Cited Findings

**Apple HIG and changes since macOS 26**
- macOS 26 sidebars looked inset and floating. A 9 Jun 2026 press report says macOS 27 makes them edge to edge, with uniform toolbars, consistent corners, selective menu icons and clearer active windows. It describes the beta. [9to5Mac](https://9to5mac.com/2026/06/09/macos-27-golden-gate-includes-these-changes-that-tahoe-critics-will-appreciate/)
- Current Sidebars guidance: show no more than two levels in general, use disclosure controls for lots of content, let people hide the sidebar, and consider hiding it as the window shrinks. Avoid critical information or actions at the bottom. Icon color guidance changed on 8 Jun 2026. **The sources differ:** the HIG still says macOS sidebars *can* float. That's optional, so it doesn't override the reported macOS 27 look. [HIG Sidebars](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/sidebars.json)
- Don't use Liquid Glass in the content layer, and use it sparingly on custom controls. Transient controls such as sliders are an exception. Updated 9 Sep 2025. [HIG Materials](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/materials.json)
- Menu icons should be sparing, purposeful and consistent within a group. Updated 8 Jun 2026. [HIG Menus](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/menus.json)
- **Newest relevant change:** on 28 Oct 2026, Apple added guidance for touch on Macs. It asks for larger tap areas or controls that expand on touch, while keeping control size and density the same for keyboard and pointer use. It doesn't set a touch size. [Designing for macOS](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/designing-for-macos.json)
- Essential controls that only appear on hover also need to work by touch. Links use a pointing hand, and the arrow is the standard pointer. Updated 28 Oct 2026. [Pointing devices](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/pointing-devices.json)
- macOS text is 13 pt by default and at least 10 pt. Controls are 28×28 pt by default and at least 20×20 pt. Don't rely on color alone. Support full keyboard access and Reduce Motion. The last change listed is 9 Jun 2025. [HIG Accessibility](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/accessibility.json)
- Avoid an appearance setting just for the app. Use at least 4.5:1 for colors, and aim for 7:1 with custom colors, especially for small text. Updated 6 Aug 2024. [HIG Dark Mode](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/dark-mode.json)
- The 7:1 figure is an Apple target, not a WCAG AA requirement. Codex [offers custom themes](https://learn.chatgpt.com/docs/reference/settings.md), so leading products don't all follow Apple's advice on appearance settings.
- App settings open in their own window from the App menu, and people expect Cmd+, to work. Task options belong where they're used. Updated 10 Jun 2024. [HIG Settings](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/settings.json)
- Provide a named New item and Show/Hide Sidebar in the menu bar. Put Find in Edit or File depending on what it searches. Updated 9 Jun 2025. [HIG Menu bar](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/the-menu-bar.json)
- Custom windows need correct main, key and inactive looks. Avoid critical actions in a bottom bar. Updated 9 Jun 2025. [HIG Windows](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/windows.json)
- Delay setup that isn't essential. Give tips in context, and keep required onboarding brief. Updated 10 Jun 2024. [HIG Onboarding](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/onboarding.json)
- Use useful progress descriptions, show progress in a consistent place, explain stalls, and offer Cancel when it's safe. Use a spinner for background or limited-space progress, without a label on it. Updated 12 Sep 2023. [HIG Progress indicators](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/progress-indicators.json)

**WCAG 2.2**
- 1.4.3 (AA): normal text needs 4.5:1. 1.4.11 (AA): the visuals needed to identify controls, their states and meaningful graphics need 3:1 against adjacent colors. Inactive controls are exempt from both. 1.4.1 (A): color can't be the only visual way to give information. 2.4.7 (AA): keyboard focus must be visible. 2.4.11 (AA): author content can't fully hide the focused component. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- **Fields and states:** not every control needs a visible boundary. If a low-contrast fill or border is the only cue that identifies an input, it must reach 3:1. Visual cues needed to show selection or focus also need 3:1. [Understanding 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)
- 2.5.8 (AA): pointer targets must be at least 24×24 CSS px. There are exceptions for spacing, equivalent controls, inline targets and browser-set sizes. The spacing check uses a 24px circle. [Understanding 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). The specification also has an "essential" exception. This doesn't mean Apple's 28 pt default or 20 pt minimum is a WCAG threshold.
- 2.4.13 (AAA) asks for a focus area at least as large as a 2px perimeter, and 3:1 between the same pixels when focused and unfocused. This is not an AA requirement. [Understanding 2.4.13](https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html)
- **Reduced motion isn't a blanket AA requirement.** 2.3.3 (AAA) covers motion started by an interaction. `prefers-reduced-motion` is a sufficient technique for it. [WCAG](https://www.w3.org/TR/WCAG22/), [C39](https://www.w3.org/WAI/WCAG22/Techniques/css/C39)
- 2.2.2 (A) covers some automatic motion that lasts more than five seconds alongside other content, unless it's essential. Motion during a preload phase can be essential if nobody can interact and people could think the app has frozen. [Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- 4.1.3 (AA): assistive technology must be able to announce status messages without moving focus. [Understanding 4.1.3](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)

### Inferences
- **Judgement:** keep the sidebar flush and opaque. Don't add fake glass, floating panels or custom traffic-light buttons. Use a native title bar unless the team can test every custom window state.
- **Judgement:** keep desktop density, but add larger invisible hit areas and an alternative to hover. Don't make every control iPad-sized.
- **Judgement:** System / Light / Dark is an optional departure from the HIG, not an accessibility failure. Keep System as the default. If manual overrides stay, move them to General.

### Gaps
- The macOS 27 sidebar and window-shape details come from press coverage, not a dedicated HIG rule or tests on the released version. Apple's [update list](https://developer.apple.com/design/whats-new/) confirms the HIG changes and macOS 27 design kits, but has no single macOS 27 checklist.
- This is a limited review, not a WCAG conformance audit. I didn't test with VoiceOver, a keyboard, zoom, real touch, Increase Contrast, Reduce Transparency or Reduce Motion.

## 4. How does this app compare, and what should change first?

### Takeaway
The app has a calm base, consistent controls, clear language and readable body text. Shared status, running activity, status and field contrast, selection, the small-window drawer and reduced motion are now fixed. The biggest remaining problems are results without structured evidence (branch, changed files, checks), static navigation that crowds out work, and setup errors with no next action. Fix these before changing the look again.

### Cited Findings

**Local evidence**

I looked at all 20 PNGs in `/private/tmp/claude-501/-Users-danangrahma-Documents-Danang-projects-prod-grade-ai-agent/1748c553-33b4-4523-97a1-321ae6dc867a/scratchpad/ui-review/`. That folder no longer exists, so only rows that still match the code at `db54c7e` are kept. Code paths start at `/Users/danangrahma/Documents/Danang/projects/prod-grade-ai-agent/ui/src/`, unless they start with `ui/`.

| Screenshots | Main observations |
|---|---|
| `menu-start.png` | Clear labels. A missing GitHub setup appears as an error, and the disabled Create button has no nearby explanation. |
| `chat-before.png`, `theme-dark.png` | Clear chat box. The centered logo competes with it. Repository setup appears as a red error. |
| `chat-reply.png` | Good reading space and expandable steps. The step text is small, and the red Delete button is the strongest header action. |
| `create-task-advanced.png`, `create-task-weekly-form.png` | Custom system prompts are explained well. With the weekly options open, the Create footer cuts off the schedule summary. It may still be reachable by scrolling. |
| `manage-tasks-result.png`, `manage-tasks-logs.png` | Result comes before logs. IDs and timestamps take priority over evidence. |
| `search-history-chats.png`, `bulk-delete-all.png` | Search and selection are clear. Task rows are tall, and fewer than four fit on screen. |
| `settings-saved.png`, `variables-type-changed.png` | Clear groups, labels and saved feedback. Red Delete buttons sit on each row. |
| `skills-review.png`, `skills-saved.png` | Strong advice to check skills before saving. The review is long, a skipped empty file looks like a serious error, and the black Enabled badge outweighs the skill name. |
| `integrations-closed.png`, `integrations-enabled.png` | State is labelled in text, and setup is easy to find. |
| `theme-code-light.png`, `theme-code-dark.png` | Both themes are readable. Code has no syntax colors. A clipped long line has no visible scroll hint. |

**Strengths to keep (observed, unless marked)**
- **First impression:** the app looks tidy and is easy to understand. Consistent headers, limited color and a stable frame help. **Judgement:** it feels competent but generic, because the logo carries more identity than the agent's work.
- **Hierarchy and writing:** New chat and New task are clear. Body text has strong contrast in both themes, and the writing explains real consequences. Black and white primary buttons keep blue available for links and focus.
- **Forms:** labels stay visible. Required repository rules change when there's a custom prompt. Schedules have a plain-language summary (`components/task/TaskForm.tsx`, `SchedulePicker.tsx`).
- **Trust:** secrets aren't shown again. Skills need a review. The sandbox warning is specific, and delete descriptions say what stays on GitHub (`components/settings/`, `components/skills/`, `Chat.tsx`, `TaskDetail.tsx`).
- **Results:** a finished run opens Result first. Logs show tool names, arguments and errors, but start with tool results collapsed (`RunItem.tsx`, `RunLogEntry.tsx`).
- **Accessibility:** native links, selects and checkboxes, labelled icon buttons, a live region for chat, and text in status badges. Standard buttons are 32–44px tall, and checkbox labels add 8px padding (`components/ui/button.tsx`, `components/chat/Chat.tsx`, `components/history/HistoryResults.tsx`).

**Weaknesses found in the code (observed)**
- Normal sidebar rows are 40px tall with 4px gaps. History and Settings both start open (`SidebarMenu.tsx:14`), above Recent chats and tasks (`SidebarContent.tsx`). At 1200×800, static navigation ended around y=512 in the old screenshots, with about four recent tasks visible (`SidebarLink.tsx`, `search-history-chats.png`).
- Below 1024px, the side panel and its Create button move below the form (`PageLayout.tsx`, `SidePanel.tsx`).

**Contrast calculations**

Method: the WCAG sRGB relative luminance formula, with transparent colors blended before comparison and no rounding before pass or fail. Text ratios use CSS colors. Sources are `index.css` and `components/ui/button.tsx`. Status badges, status icons, Delete, field outlines and the selected sidebar row now pass AA at `db54c7e`, so their rows were removed.

| Item | Light | Dark | Result |
|---|---:|---:|---|
| Body text on page / card / field | 17.74 / 16.56 / 15.02 | 16.44 / 14.94 / 12.99 | Pass |
| Secondary text on page / card / field | 6.03 / 5.63 / 5.10 | 7.36 / 6.69 / 5.82 | Pass AA. Every light value, plus dark card and field, is below Apple's 7:1 target. |
| Disabled Create text | 3.38 | 5.41 | Exempt while disabled, so not a WCAG failure. Still weak in light. |

- Red setup text passes on the page at 5.61 light and 7.15 dark. Its problem is **meaning and the missing action**, not contrast.
- The focused chat box adds no extra ring to its 1px border. The border passes 3:1 against the page, but is thinner than the 2px area used by AAA 2.4.13. That isn't an AA failure.
- The collapsed "1 step" control uses 12px text with a 16px line, and adds no padding. This is below Apple's 20 pt minimum, but may pass WCAG through the spacing exception. Measure the rendered target first.

### Inferences

**Prioritized recommendations**

P0 means it can mislead people about work or block basic use. P1 is the next step for usability and trust. P2 is polish. Effort (S/M/L) and priority are **judgement**. Links support the principle, not the exact layout, which is also judgement. No P0 items remain.

| # | Page | What's wrong | What to change | Why and source | Effort |
|---|---|---|---|---|---|
| **P1.1** | **Task result** | Implemented: a receipt with outcome and the reported PR URL, other fields marked "Not reported" (`RunReceipt.tsx`, backend `run_store.py:204`). Missing: branch, changed files and checks are never reported, the receipt sits below the instruction, and IDs and exact times still fill the run card and side panel (`RunItem.tsx:36`, `TaskInfo.tsx`). | Capture branch, changed files and checks **actually run**. Move the receipt above the instruction, with a one-sentence result and the next action. Keep earlier runs separate. Put IDs, model and exact times under Technical details. For custom non-repo tasks, show the output instead of empty PR fields. | [GitHub](https://github.blog/changelog/2026-01-26-introducing-the-agents-tab-in-your-repository) links diffs and PRs, [Claude](https://code.claude.com/docs/en/desktop) shows changes and CI, and [Cursor 3](https://cursor.com/blog/cursor-3) provides evidence. Receipt design: **judgement**. Structured results need backend work. | M for layout, L for data |
| **P1.2** | **Sidebar** | Open History and Settings menus push work down. Repeated "Monthly report" rows look the same. | Move Recent work above settings. Group active work under clear headings, then show recent chats and tasks. Close History and Settings by default unless their page is open, but keep their new menu structure. Use rows around 32px tall and add a project or next-run hint when names repeat. Let people hide the sidebar. Only add Blocked if the app can detect it. | [Claude](https://claude.com/blog/claude-code-desktop-redesign), [Zed](https://zed.dev/blog/parallel-agents) and [Cursor 3](https://cursor.com/blog/cursor-3) put sessions at the center. [Linear](https://linear.app/now/behind-the-latest-design-refresh) makes navigation recede. The 32px height is **judgement**, not an HIG number. | M |
| **P1.3** | **First run, New chat and New task** | Implemented: repositories are optional, so people can chat or run a task without GitHub (`TaskForm.tsx`, `NewChat.tsx`). Missing: GitHub setup is still a red error with Retry and no Settings link (`RepoMultiSelect.tsx:112`, `LoadError.tsx`), and Create is disabled without explanation. | If setup is missing, show a neutral "Connect GitHub" action linked to its setting. Use red and Retry only for failed requests. On first run, show what's missing for this action: model connection, repository access if needed, then first task. Keep the user's draft. Explain the disabled Create button beside it. | Apple recommends [brief, contextual setup](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/onboarding.json). Devin replaced an empty page with a [setup checklist](https://docs.devin.ai/release-notes/2026.md). Exact flow: **judgement**. | M |
| **P1.6** | **New task** | Implemented: New chat is one centered box with Repositories and Model under it, and the chat page has Model inside the box (`e01e438`). Missing: on task pages, Create sits in the panel footer below the form in narrow windows. | Keep related options together, but put Create near the end of the main flow in narrow windows. Make sure the full schedule summary is visible before submitting. | [Linear](https://linear.app/now/behind-the-latest-design-refresh) limits attention on supporting elements. Layout: **judgement**. | S |
| **P1.7** | **Task and chat activity** | Implemented: tool results are paired with their calls by ID (`RunLogs.tsx:20`). Missing: no grouped summaries, failures aren't surfaced first, exact timestamps sit on every row, and chat steps are raw text (`ChatMessage.tsx:5`). | Start with grouped summaries such as "Searched 4 files". Put failures first, with a direct link to the full step. Keep original commands, arguments and errors available. Don't hide failures in a group or use unverified AI summaries. | [GitHub](https://github.blog/changelog/2026-01-26-introducing-the-agents-tab-in-your-repository) and [Claude](https://code.claude.com/docs/en/desktop) use groups or summaries. [Devin](https://docs.devin.ai/release-notes/2026.md) filters activity. | M |
| **P1.8** | **Native window and keyboard use** | `ui/src-tauri/src` adds no menu or shortcuts, so at most Tauri's default menu appears. The UI only handles Enter to send. | Add New Chat or New Task to File, plus Find, Show/Hide Sidebar and Cmd+, for Settings. Put every command in a menu, and don't override system shortcuts. Open a native settings window later if it's worth the work. | [HIG Menu bar](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/the-menu-bar.json) and [Settings](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/settings.json). Phasing: **judgement**. | M |
| **P2.2** | **Task and chat history** | Task cards are about 144px tall with 12px gaps, so fewer than four fit. Creation times include seconds. Scheduled tasks don't show the next run (`TaskHistory.tsx:41`). | Use compact rows with title and status on one line, then project and a useful time. Show the next run for schedules, and relative times otherwise. Keep exact dates available by keyboard and touch. Show "Select" or a quiet row checkbox before bulk actions. | [Warp](https://docs.warp.dev/terminal/windows/vertical-tabs.md) supports compact details, and [Linear](https://linear.app/now/behind-the-latest-design-refresh) kept density while quieting structure. Keep essential actions [available without hover](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/pointing-devices.json). Exact layout: **judgement**. | M |
| **P2.3** | **Empty pages** | Empty chat starts with a large logo and a generic question (`NewChat.tsx:49`). Empty history only says "No chats yet." or "No tasks yet.", and a search with no results only says "No matches." (`HistoryResults.tsx:86`). | Start chat with the prompt and one short explanation of what will happen. Offer up to three real, editable examples that never run automatically. Give empty history one New action. If a search has no results, offer Clear filters instead. | [HIG Onboarding](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/onboarding.json) favors learning by doing. Exact wording and examples: **judgement**. | S |
| **P2.4** | **Settings and Secrets** | Implemented: the saved list comes before the form, and System is the default theme (`VariableSettings.tsx:23`, `lib/theme.ts`). Missing: red Delete buttons repeat on rows (`VariableList.tsx:50`), and theme overrides stay at the bottom of the sidebar (`SidebarContent.tsx:88`). | Open a focused Add/Replace form, and keep saving explicit. Disable Save until something changes, but give a nearby reason if needed. Move row deletion into a labelled menu, with confirmation. Move Theme to General, or remove manual overrides. | HIG advises against [critical actions at the bottom of the sidebar](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/sidebars.json) and [app-only appearance settings](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/dark-mode.json). Theme isn't critical, so moving it is **judgement**, as are the form changes. | M |
| **P2.5** | **Skills** | Every imported skill is expanded. A skipped empty file looks like a failed import (`SkillReview.tsx:72`). A black Enabled badge and a separate Disable button compete with the name (`SkillCard.tsx:28`). | Show a compact review with name, source, changes and warnings. Require people to open each skill's instructions before saving, and keep them editable. Use a warning icon and "1 file skipped" for a partial import. Replace the badge and button with one labelled on/off control. Consider a more meaningful instruction icon. | [NN/g](https://nngroup.com/articles/ai-sparkles-icon-problem/) supports established icons and labels, but doesn't say this icon fails. Review changes are **judgement**. Keep the current warning. | M |
| **P2.6** | **Chat code, both themes** | Implemented: a keyboard-accessible Copy button that confirms "Copied", and focusable code blocks (`Markdown.tsx:6`). Missing: no syntax colors, no Wrap lines action, and no visible scroll hint for a clipped long line. | Add an optional Wrap lines action and a visible focus style for scrollable code. Add restrained syntax colors only if each passes 4.5:1. Don't depend on hover. | [Pointing-device guidance](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/pointing-devices.json), [WCAG text contrast](https://www.w3.org/TR/WCAG22/) and **judgement**. Horizontal scrolling may already work. | S |
| **P2.7** | **All pages and themes** | Light uses cool blue-gray. Dark uses neutral gray and a pure black sidebar (`index.css`). Nested cards are separated only by very weak fills. | Build both themes from the same roles: window, content, raised, control and code. Use one hue family, or a deliberate neutral one. Remove cards that only wrap another card. Keep quiet decorative separators. Keep Geist unless testing shows a problem. | Linear used [perceptual inputs](https://linear.app/now/how-we-redesigned-the-linear-ui) and then [quieted structure](https://linear.app/now/behind-the-latest-design-refresh). **Judgement**: don't copy its warm palette. Pure black isn't a failure. | M |
| **P2.8** | **All moving UI** | Implemented: a `prefers-reduced-motion` rule stops animations (`index.css:132`). Missing: with normal motion, the chat "Working…" text pulses and running icons spin for as long as a run lasts (`ChatMessage.tsx:39`, `StatusIcon.tsx:14`). | Keep one subtle normal activity cue at most. Test long runs for 2.2.2, and stop repeated decorative pulses. | [WCAG 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html). | S |
| **Separate work** | **Integrations** | Expandable setup text is useful, but black state badges and separate action buttons take attention (`InstanceStatus.tsx`, `InstanceItem.tsx`). | In the planned redesign, separate *available*, *needs setup*, *connected* and *error*. Show the next setup action first. Keep permissions and tools inspectable. Don't label a saved connection "working" unless it was tested. | **Judgement.** Detailed discovery design is deliberately excluded. | Separate |

**Suggested order (judgement):** finish results and setup first (P1.1, P1.3). Then the sidebar and activity grouping (P1.2, P1.7). Native menus and the remaining chat and form fixes follow (P1.8, P1.6). Do the visual polish last.

### Gaps
- **Static images can't show:** motion quality, frame rate, flicker, update delay, scroll behavior, hover changes, focus order, real hit areas, screen-reader output, or whether a partly visible item can be reached. Code gives evidence for some of these, but doesn't prove how the app behaves.
- **Headless Chrome can't show:** native title bars, traffic-light buttons, active and inactive windows, menus, dragging, resizing, full screen, materials, Dock behavior, notifications, macOS rendering or system accessibility settings. `ui/src-tauri/tauri.conf.json` sets 1200×800 with a 480×600 minimum, but doesn't prove how the window looks or behaves.
- **States not shown:** running, pending, cancelling, failed and cancelled tasks, a reply in progress, backend startup errors, empty history, an unconfigured LLM, open model or repository menus, and delete dialogs. Comments on these use code where stated. `menu-start.png` already has a model configured, so it isn't a complete first run.
- There are no small-window images for settings, history or task details. Dark images only cover new chat and code replies, so other dark results come from CSS or code. I didn't test other colors, high contrast, zoom or languages.
- The screenshots predate `db54c7e`. Rows kept above still match the code, but layouts may differ.
- Changed-file, branch and check data aren't in the API: the backend only extracts a PR URL from the result text (`backend/src/coding_agent/core/tasks/run_store.py:204`). I didn't check notifications. Confirm data sources before committing to P1.1.
- `index.css` has no separate outline rule for native links, checkboxes or disclosures. It sets a 50% blue outline color globally, but WebKit may render native focus outlines differently. Test them in the real app before calling them a failure or pass.
- This review hasn't been tested with users. Recommended sizes, layout and wording are starting points.
