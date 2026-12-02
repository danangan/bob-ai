# Integrations offered by AI assistants and coding agents (checked 1–2 December 2026)

Updated 2026-12-02 against commit db54c7e: implemented items removed.

Unless a date is given, a source is an undated live page read on **2026-12-01**. "Offered" means a vendor lists it. It doesn't mean people use it. Sources marked **[search extract]** were seen only as a search-tool summary. The pages couldn't be opened, so confirm these claims before using them as key evidence. On 2026-12-02, the matrix was checked again against the saved pages, and a few uncertain claims were checked against live pages. Other sources weren't re-read.

## 1. Which integrations do major products offer or feature, and which appear most?

### Takeaway
Across eight product catalogs, **Figma and Cloudflare appear in all eight**. **Slack, Supabase, Vercel and Microsoft 365/Teams appear in seven**. Nine services appear in six, including Datadog, Grafana and Stripe. Coding agents and general assistants often share a catalog, so these totals don't separate their users. **Slack and Figma** are in all three featured lists checked (Claude, Cursor and Copilot). Use the counts as a measure of supply, not popularity.

Implemented, so removed from the matrix: Linear, Notion, Sentry and Atlassian (Jira and Confluence), in `backend/src/coding_agent/core/integrations/registry.py:10-17`.

### Cited Findings

#### Product changes that make older comparisons out of date
- **Cursor:** SpaceX completed its acquisition, according to Cursor's announcement (undated in the text read). — [Cursor](https://cursor.com/blog/joining-spacex). The deal was announced on 2026-06-16. — [TechCrunch](https://techcrunch.com/2026/06/16/spacex-to-acquire-cursor-for-60b-in-stock-days-after-blockbuster-ipo/) **[search extract]**
  - Cursor's documentation links now redirect to docs.grok.com. They call the product "Grok Build" and the Cursor part its "Agents Window", alongside a separate "Terminal UI". The marketplace is still at cursor.com, and Slack still uses `@Cursor`. — [MCP docs](https://docs.grok.com/build/agents-window/mcp.md), [Slack, Linear and Notion help](https://docs.grok.com/build/agents-window/help/integrations/third-party.md)
- **Windsurf** became **Devin Desktop** on 2026-06-02. It is the same IDE under a new name. — [Devin FAQ](https://docs.devin.ai/desktop/devin-desktop-faq.md). Its older Cascade agent is labelled "legacy". — [Devin Desktop docs index](https://docs.devin.ai/_llms/en/desktop.txt)
- **Gemini CLI:** Google announced its move to **Antigravity CLI** on 2026-05-19. From 2026-06-18, Gemini CLI and the Gemini Code Assist IDE extensions were to stop serving free, Google AI Pro and Ultra users. This isn't a shutdown for every customer. Gemini CLI extensions became Antigravity plugins. — [Google](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)
- **ChatGPT and Codex** now use one public plugin catalog, covering ChatGPT on the web, desktop and mobile, and Codex. Codex CLI has its own plugin browser. The IDE extension doesn't support plugins. — [OpenAI](https://learn.chatgpt.com/docs/plugins.md). Codex plugins launched in late March 2026. — [The New Stack](https://thenewstack.io/openais-codex-gets-plugins/) **[search extract]**
- **GitHub Copilot connectors** began rolling out in **public preview on 2026-10-28** with 26 services, on all Copilot plans. Copilot Business and Enterprise need an admin to turn on the preview policy. — [GitHub changelog](https://github.blog/changelog/2026-10-28-connect-your-tools-to-copilot-without-all-the-setup/). The current list has **34 services** and is still in preview. — [GitHub docs](https://docs.github.com/en/copilot/reference/supported-connectors)
  - Box, Buildkite, Calendly, ClickUp, Mixpanel, Supabase, Webflow and Wix had been added by 2026-11-19, the date of this secondary report. — [Data Studios](https://www.datastudios.org/post/github-copilot-team-plugin-defaults-ga-8-new-mcp-connectors). All eight are on the [official list](https://docs.github.com/en/copilot/reference/supported-connectors). A search summary gave 2026-11-18 as the exact date, but **GitHub's announcement wasn't found, so that date is unverified**.
- **Claude:** its public marketplace shows 1,252 connectors and 559 plugins. — [Claude Marketplace](https://claude.com/marketplace/connectors-plugins). The official Claude Code plugin catalog lists **316 plugins**. This was counted from its JSON file, and many aren't integrations with outside services. — [Anthropic repository](https://github.com/anthropics/claude-plugins-official)

#### Matrix: services and products

**Yes** = named in the source for that column. **–** = not found there. A dash doesn't prove that the product can't use the service, because most also accept custom MCP servers. Entries may be tools, skills, a built-in integration or both, so they aren't equivalent. Matches were made by name, not by testing each integration.

| Column | What was checked |
| --- | --- |
| **Claude** | [Claude Marketplace](https://claude.com/marketplace/connectors-plugins) or its service pages, or the [official Claude Code plugin catalog](https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/.claude-plugin/marketplace.json) |
| **OpenAI** | 65 entries in [OpenAI's plugin repository](https://raw.githubusercontent.com/openai/plugins/main/.agents/plugins/marketplace.json). **This undercounts ChatGPT and Codex**: it wasn't confirmed as the full live directory. OpenAI's docs also name HubSpot and GitLab ([docs](https://learn.chatgpt.com/docs/plugins.md)), but the matrix doesn't count them. |
| **Cursor** | [Cursor Marketplace](https://cursor.com/marketplace), now the Grok Build Marketplace, and built-in integrations in its [docs index](https://docs.grok.com/llms.txt) |
| **Copilot** | GitHub's [supported connectors](https://docs.github.com/en/copilot/reference/supported-connectors). **All in preview.** |
| **Devin** | [Integrations](https://docs.devin.ai/integrations/overview.md) and [named MCP servers](https://docs.devin.ai/work-with-devin/mcp.md). The docs say there are more, so this may undercount. |
| **Factory** | Connector table in [Factory's docs](https://docs.factory.com/harness/connectors.md) |
| **Antigravity** | [Google Antigravity Marketplace](https://antigravity.google/docs/marketplace) |
| **M365** | Microsoft 365 Copilot's [federated connectors](https://learn.microsoft.com/en-us/microsoft-365/copilot/connectors/federated-connectors-overview), updated 2026-11-30. Doesn't include connectors that copy data into Microsoft's index. |

| Service | Claude | OpenAI | Cursor | Copilot | Devin | Factory | Antigravity | M365 | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Figma | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | **8** |
| Cloudflare | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | **8** |
| Slack | Yes | Yes | Yes | Yes | Yes | Yes | – | Yes | **7** |
| Supabase | Yes | Yes | Yes | Yes | Yes | Yes | Yes | – | **7** |
| Vercel | Yes | Yes | Yes | Yes | Yes | Yes | Yes | – | **7** |
| Microsoft 365 or Teams¹ | Yes | Yes | Yes | Yes | Yes | Yes | – | Built in | **7** |
| Datadog² | Yes | Yes | Yes | – | Yes | Yes | Yes | – | **6** |
| Grafana | Yes | – | Yes | Yes | Yes | Yes | Yes | – | **6** |
| Stripe | Yes | Yes | Yes | – | Yes | Yes | Yes | – | **6** |
| Gmail | Yes | Yes | Yes | – | – | Yes | Yes | Yes | **6** |
| Google Calendar | Yes | Yes | Yes | – | – | Yes | Yes | Yes | **6** |
| Airtable | Yes | Yes | Yes | Yes | Yes | – | – | Yes | **6** |
| Canva | Yes | Yes | Yes | Yes | – | – | Yes | Yes | **6** |
| monday.com | Yes | Yes | Yes | – | – | Yes | Yes | Yes | **6** |
| Zapier | Yes | – | Yes | – | Yes | Yes | Yes | Yes | **6** |
| Google Drive | Yes | Yes | Yes | – | – | Yes | Yes | – | **5** |
| Neon | Yes | – | Yes | Yes | Yes | Yes | – | – | **5** |
| MongoDB | Yes | – | Yes | – | Yes | – | Yes | Yes | **5** |
| Asana | Yes | – | Yes | – | Yes | Yes | – | Yes | **5** |
| ClickUp | Yes | Yes | Yes | Yes | – | – | Yes | – | **5** |
| Netlify | Yes | – | Yes | Yes | Yes | – | Yes | – | **5** |
| PagerDuty | Yes | – | Yes | – | Yes | Yes | – | – | **4** |
| incident.io | Yes | – | Yes | – | Yes | – | Yes | – | **4** |
| PostHog | Yes | Yes | Yes | – | – | Yes | – | – | **4** |

1. This row combines different Microsoft products: Outlook, SharePoint, OneDrive and Teams tools; built-in Teams integrations; and Work IQ in Copilot. Don't treat its total as a Teams total. Examples: [Claude's Microsoft 365 connector](https://claude.com/docs/connectors/microsoft/365.md), [Devin's Teams integration](https://docs.devin.ai/integrations/microsoft-teams.md), [Copilot and Work IQ](https://docs.github.com/en/copilot/concepts/customizations/copilot-connectors).
2. The Claude Code catalog says its Datadog plugin is **in preview**. — [Anthropic catalog](https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/.claude-plugin/marketplace.json). A search summary also called Cursor's listing a preview, but no such label was found on the [Cursor page](https://cursor.com/marketplace/datadog). **Its preview status is unverified.**

- **Other products:** these didn't have a comparable catalog.
  - **JetBrains:** AI Assistant 2026.3 connects to MCP servers through JSON and can import Claude Desktop's configuration. It sends users to the official MCP repository. An admin can set up the servers and restrict others. — [JetBrains AI Assistant](https://www.jetbrains.com/help/ai-assistant/mcp.html). Junie CLI has an installation assistant. In ACP (Agent Client Protocol) clients, `/mcp <server>` shows that server's tools. JetBrains Air can share servers between agents. — [Junie](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html)
  - **Google Jules:** the integrations page read lists only Render. It describes agents starting in response to events such as failed webhooks. — [Jules](https://jules.google/docs/integrations/)
  - **Gemini Apps:** users choose Connected Apps under Customize > Connectors. The page shows supported actions, and `@` chooses an app. Examples include Workspace, Spotify and WhatsApp on Android. — [Google](https://support.google.com/gemini/answer/13695044?hl=en). Workspace must use the same account as Gemini. — [Google](https://support.google.com/gemini/answer/15229592?hl=en)
  - **Microsoft's consumer Copilot** offers OneDrive, Outlook.com, Google Drive, Gmail, Google Calendar and Google Contacts. This is a separate product from Microsoft 365 Copilot. — [Microsoft](https://support.microsoft.com/en-us/Microsoft-Copilot/connecting-microsoft-copilot-to-other-services) **[search extract]**

#### What products feature
- **Claude's "Top connectors"** are Google Drive, Gmail, Google Calendar, Canva, Notion, Microsoft 365, Figma, Slack, Atlassian, HubSpot, Asana and Linear. — [Claude Marketplace](https://claude.com/marketplace/connectors-plugins). Anthropic says directory ranking is **based on usage**, with no paid placement. — [Anthropic](https://claude.com/docs/connectors/directory.md)
- **Cursor's first 12 featured plugins** are Google Drive, Google Calendar, Gmail, Granola, Datadog, Atlassian, Slack, Figma, Supabase, Sentry, Linear and Notion. — [Cursor](https://cursor.com/marketplace)
- **Copilot's launch announcement** names Slack, Figma, Notion, Sentry, Linear, Atlassian Rovo, Cloudflare, Vercel and Work IQ. — [GitHub, 2026-10-28](https://github.blog/changelog/2026-10-28-connect-your-tools-to-copilot-without-all-the-setup/)
- **Factory's overview** names Linear, Jira, Notion, Slack, Sentry and Google Workspace. — [Factory](https://docs.factory.com/harness/connectors.md)
- **Devin** has guides to built-in integrations for source control, Slack, Teams, Jira, Linear, incident.io, PagerDuty and Pylon. It presents Sentry, Datadog, databases and Notion as plugins or MCP servers. — [Devin](https://docs.devin.ai/integrations/overview.md)

#### Evidence of use
- **Claude's "Top connectors"** are the best current sign of broad use, but no numbers are published and they cover all Claude users. The docs say the directory ranking is usage-based. They don't explicitly say how the public "Top connectors" section is chosen. — [ranking](https://claude.com/docs/connectors/directory.md), [list](https://claude.com/marketplace/connectors-plugins)
- **Cursor, 2025 (old):** Cursor's Eric Zakariasson reportedly gave the top five MCP servers as Context7, Supabase, Playwright, Figma and GitHub. He also reported a sharp rise in use after one-click installation. This is another vendor's account of his talk, dated 2025-08-29, with no counts. It's older than the Cursor marketplace. — [WorkOS](https://workos.com/blog/mcp-night-2-0-demo-recap-cursor-eric-zakariasson)
- **Stacklok, 2026:** its survey of technical leaders says nearly half of software companies use MCP in production, with 19% in broad production. Stacklok sells MCP products, and the page has no ranking by service. — [Stacklok](https://stacklok.com/resources/state-of-mcp-in-software-2026/)
- **Independent surveys:** the [Stack Overflow results announcement (2026-10-06)](https://stackoverflow.blog/2026/10/06/the-results-of-the-2026-developer-survey-are-here/) and [JetBrains article (August 2026)](https://blog.jetbrains.com/research/2026/08/ai-coding-agent-adoption-2026/) had no breakdown by integration in the text read. Neither did the text read from Stack Overflow's [AI results page](https://survey.stackoverflow.co/2026/ai). Charts and the full data weren't checked.
- **Opinion:** an incident.io essay describes agents using company MCP gateways and says companies want to add products such as Linear and Datadog. It's one vendor's forecast, not usage data. — [incident.io](https://incident.io/blog/eng-in-2027)

### Inferences
- For a coding agent, look first at **Slack and Figma**. They combine wide availability, featured placement and a clear step in coding work. Datadog or Grafana comes next.
- Gmail and Calendar rank highly for general assistants, but are weaker evidence for coding. Neither is in Copilot's connector list or was found in the Devin docs checked.
- Cloudflare, Supabase and Vercel suit projects built on those platforms. A total of 7 or 8 doesn't mean most developers use them.
- Supporting custom MCP servers covers less common services, so a service needs a dedicated integration only if it improves setup, limits or triggers.

### Gaps
- Jules was checked only through its integrations page, so its MCP support is unknown. Microsoft's consumer Copilot page couldn't be opened.
- No independent ranking for 2026 was found that shows which integrations coding-agent users actually use. GitHub stars, catalog size and installs can't answer that.
- The live ChatGPT, Codex and Devin catalogs couldn't be fully counted, and a dash in their columns is especially weak evidence. Some services have several listings, run by different publishers. Their release status and plan limits weren't checked one by one.

## 2. What do developers use each service for, and which give the best context and actions?

### Takeaway
The clearest documented path goes from **an error to its cause, a fix, tests and a pull request**, using Sentry, Datadog or incident tools. Linear, Slack and Pylon can start work and receive updates. Figma, Notion and databases mainly supply context. These are documented workflows, and most aren't measured evidence of use.

Implemented: on-demand reads and actions for Sentry, Linear and Notion, and scheduled tasks. Missing: starting tasks from service events, posting to Slack, editing Notion pages, and approval before posting.

### Cited Findings

| Service | Documented coding workflow | Useful context | Useful actions | Source and evidence |
| --- | --- | --- | --- | --- |
| **Sentry** | Start on a new or changed error. Group related errors and find the cause from stack traces, releases and code. Fix only when confident, with tests where feasible. Otherwise, write a follow-up plan. | Stack traces, frequency, affected users and releases | Start analysis, update an issue | [Cursor template](https://cursor.com/marketplace/automations/investigate-sentry-issues) and [trigger docs](https://docs.grok.com/build/agents-window/cloud-agent/automations.md): offered |
| **Sentry** | Sentry's Seer finds the cause and plans a fix, then hands them to Claude, Cursor or Copilot. **This handoff works only with GitHub.** | Cause and plan | Start the agent. Cursor can implement it in the background, and Copilot can open a pull request. | [Sentry](https://docs.sentry.io/product/ai-in-sentry/seer/autofix.md): offered by the service itself |
| **Datadog** | An alert starts a session, which compares logs with deployments and traces the error to code. The example needs a separate service to pass alerts to Devin's API. | Logs, metrics, monitors and deployments | Report the cause | [Devin](https://docs.devin.ai/use-cases/gallery/api-datadog-alert-investigation.md): offered |
| **Grafana** | Query logs and metrics to investigate a failing service | Logs and metrics | Dashboards and alerts, if given write access | [Copilot](https://docs.github.com/en/copilot/concepts/customizations/copilot-connectors), [Factory](https://docs.factory.com/harness/connectors.md): offered |
| **Slack** | Find the thread where the API design was agreed before changing code | Decisions, threads and links | Post an update after approval | [Copilot](https://docs.github.com/en/copilot/concepts/customizations/copilot-connectors), [Factory](https://docs.factory.com/harness/connectors/slack-connector.md): offered |
| **Slack** | Find bug reports in a channel and open a fix. Or let an alert bot's message start an investigation that can lead to a pull request and an updated runbook. | Report, alert and thread | Start a task, reply, open a pull request | [Cursor](https://cursor.com/marketplace), [Factory](https://docs.factory.com/automations/incident-response.md): offered |
| **Linear** | Assign a ticket or add a label, then investigate it or open a pull request | Request and status | Start a task, update the issue | [Devin](https://docs.devin.ai/integrations/linear.md), [Devin example](https://docs.devin.ai/use-cases/gallery/linear-bug-triage-automation): offered. [Cursor](https://docs.grok.com/build/agents-window/cloud-agent/automations.md) triggers on a new issue, a status change or the end of a cycle. |
| **Figma** | Read a linked design, take its tokens, build the UI and compare the result with the mockup | Layout, components and design tokens | Some products can also send UI to Figma, but code from a design doesn't need this | [Devin](https://docs.devin.ai/use-cases/gallery/figma-design-implementation.md), [Cursor](https://cursor.com/marketplace): offered |
| **Notion** | Publish a rollout plan from the code, with pull request links. Or mention or assign an agent in Notion (**Cursor beta; needs Notion Business or Enterprise**). | Specifications, pages and tasks | Create or update a page, start a task | [Factory](https://docs.factory.com/harness/connectors.md), [Cursor](https://docs.grok.com/build/agents-window/help/integrations/third-party.md): offered |
| **PagerDuty or incident.io** | Investigate when an incident changes. PagerDuty can also supply incidents, services and on-call schedules. | Incident, service and on-call details | Start a task. Change incidents only with write access. | [Devin PagerDuty](https://docs.devin.ai/integrations/pagerduty.md), [Devin incident.io](https://docs.devin.ai/integrations/incident-io.md), [Cursor](https://docs.grok.com/build/agents-window/cloud-agent/automations.md): offered |
| **Database** | Query real records or inspect the live schema while writing code | Schema and allowed records | Usually none. Docs recommend a read-only database user. | [Claude Code](https://code.claude.com/docs/en/mcp.md), [Devin](https://docs.devin.ai/work-with-devin/mcp.md), [Antigravity](https://antigravity.google/docs/mcp): offered |
| **Vercel, Netlify or CI** | Read deployment or build logs to debug a failure | Build and deployment status, logs | Deploying has a wider effect than reading logs | [Claude Code catalog](https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/.claude-plugin/marketplace.json) for Vercel, [Antigravity](https://antigravity.google/docs/mcp) for Netlify and Heroku: offered |
| **Google Drive or Microsoft 365** | Find requirements in Teams or SharePoint, then suggest code and tests | Requirements and decisions | Writing to documents isn't needed for this workflow | [Copilot and Work IQ](https://docs.github.com/en/copilot/concepts/customizations/copilot-connectors): Microsoft 365 offered. No comparable coding example was found for Google Drive. |
| **Pylon** | Send a support ticket to engineering and report progress on it | Issue, account and contact | Start a task, post updates. Changing issues or accounts is optional. | [Devin](https://docs.devin.ai/integrations/pylon.md): offered. Not counted in the matrix. Factory also lists Pylon. |

- **Reading isn't always safe.** Devin warns that Pylon tickets may contain prompt injection, and creates a restrictive security profile when Pylon is connected. — [Devin](https://docs.devin.ai/integrations/pylon.md). Claude Code gives the same warning about MCP servers that fetch outside content. — [Anthropic](https://code.claude.com/docs/en/mcp.md)
- **Tools and triggers are different integrations.** Factory's Slack connector works as the user and doesn't respond to mentions. Its separate Slack delegation integration does. — [Factory](https://docs.factory.com/harness/connectors/slack-connector.md). Devin also separates built-in integrations that start sessions from MCP tools. — [Devin](https://docs.devin.ai/integrations/overview.md)

### Inferences
- **Best context for code:** Datadog or Grafana for live failures, Figma for UI, Slack for decisions, and a read-only database for data.
- **Best actions with a limited effect:** start a task from an assigned Linear issue, or reply in the original Slack thread. Broad messaging, database writes, incident changes and production deployments carry more risk.
- A useful order of work is **read the source, do the coding work, show a draft update, then post it after approval**.
- A local desktop app can read on demand and check on a schedule without accepting outside requests. Events need polling, an outgoing connection or a hosted relay, depending on what each service supports. Many of the cloud triggers above can't simply be copied into a local app.

### Gaps
- No measured results comparing services by code quality, time saved or number of workflows were found. The "best" choices above are judgments, not rankings.
- Not every service's current tool list or webhook support was checked. Check the service's official docs before choosing what to build.
- No case study with usage numbers for each integration was found. A broader search found mostly forecasts and vendor guides.

## 3. How do products let people explore integrations?

### Takeaway
The common pattern is a **searchable catalog, a detail page, sign-in, and then status and tool controls**. Claude has the clearest public example of showing tools before connecting. In several products, installing, connecting and turning on tools are separate steps.

Implemented: a searchable catalog with a category filter, a "Your instances" list, a detail page with setup steps and the tool list (write tools labelled "Makes changes") before adding, and Enabled, Disabled and Not working badges (`ui/src/components/settings/integrations/IntegrationCatalog.tsx:25-104`, `IntegrationDetail.tsx:94-113`, `InstanceStatus.tsx:4-11`). Missing: custom MCP servers, icons and publisher, a Needs attention filter, a connection test, per-agent or per-project availability, and repository-based suggestions.

### Cited Findings
- **Claude:**
  - **Finding one:** the public site offers search, 17 categories, types (Web, Desktop extension and Interactive), and sorting by recommended, most popular, trending, newest or name. — [Marketplace](https://claude.com/marketplace/connectors-plugins). The app offers search and categories. — [Getting started](https://claude.com/docs/connectors/getting-started.md)
  - **Trust labels:** connectors are marked Verified or Community, and ones people add themselves are Custom. Verified means Anthropic tested the tools, but it's **not a security audit**. Tools can change later. — [Verification](https://claude.com/docs/connectors/verification.md)
  - **Detail page:** Sentry's page is public, so it can be read before connecting. It shows the publisher, category, sign-in requirement, date added, server URL, documentation, support, privacy policy, **tool names** and related connectors. — [Sentry page](https://claude.com/marketplace/connectors/sentry). Help pages say connector pages also show use cases, read/write abilities and availability. — [Help Center](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities)
  - **Connecting:** some ask for a server URL or region first. Users then sign in and review the requested access. If access is lost, **Reconnect** appears. — [Getting started](https://claude.com/docs/connectors/getting-started.md)
  - **After connecting:** each chat can turn a connector on or off without signing out. — [Getting started](https://claude.com/docs/connectors/getting-started.md). Claude can also suggest connectors in chat, and people can turn suggestions off. — [Directory](https://claude.com/docs/connectors/directory.md)
- **ChatGPT and Codex:** users search or browse, **open a plugin's details**, and install it. They connect during installation or on first use. Tabs separate plugins from OpenAI, the workspace and the user, and a separate row shows installed ones. Users can describe a task or choose a plugin with `@`. Codex CLI uses `/plugins`, where Space turns an installed plugin on or off. **Uninstalling a plugin doesn't disconnect its separate account connection.** — [OpenAI](https://learn.chatgpt.com/docs/plugins.md)
  - "Sign in with ChatGPT" is **rolling out in beta** for partners such as Airtable, GitLab, HubSpot, Notion, Supabase and Vercel. It shares the user's name, email address and any profile picture. Permission to use the service's data is a **separate approval**. — [OpenAI](https://learn.chatgpt.com/docs/plugins.md)
- **Cursor:** Customize manages plugins, skills and MCP servers together, filtered by user, workspace or team. It has one-click installation and a **leaderboard** of plugins popular with the team. — [Customize](https://docs.grok.com/build/agents-window/customize-cursor.md). Official plugins are reviewed by a person before listing. — [Plugins](https://docs.grok.com/build/agents-window/plugins.md). The public marketplace separates plugins from automation templates and has featured and recent sections. — [Marketplace](https://cursor.com/marketplace)
- **Copilot (preview):** the desktop app can filter MCP servers to **GitHub verified**, and the CLI has a Connectors view in `/mcp`. People connect once and can use the service in the app, CLI, VS Code, and cloud sandboxes. It **doesn't yet work in sessions on GitHub Actions**, such as after assigning an issue to Copilot. — [GitHub](https://docs.github.com/en/copilot/concepts/customizations/copilot-connectors)
- **Devin:** users install a plugin, connect its MCP server, then check its status. Installation doesn't grant access. Custom HTTP and SSE servers have **Test tools**, but custom STDIO servers can be tested only in a session with **Use MCP**. Error messages say whether to check the address, sign-in details or a timeout. — [Devin](https://docs.devin.ai/work-with-devin/mcp.md)
- **Factory:**
  - **Catalog and setup:** it has search and categories, guided sign-in, "Suggest a connector", and service-specific setup such as Grafana roles or Splunk's port. **Connect** is disabled until an admin sets up any required OAuth app. People can also ask the agent to connect a service, and it returns a sign-in link. — [Connectors](https://docs.factory.com/harness/connectors.md)
  - **MCP manager:** `/mcp` shows each server's status and tools. People can turn a server off without removing it. — [MCP](https://docs.factory.com/harness/mcp.md)
- **Antigravity:** Customizations has Marketplace and Installed tabs. A plugin's card opens its details and the features it includes. — [Marketplace](https://antigravity.google/docs/marketplace), [MCP](https://antigravity.google/docs/mcp)
- **Claude Code:** `/mcp` shows status and failure details. Organization-managed connectors are labelled, and connectors that have never been signed in to are grouped under "Show unused connectors". A repository's MCP servers need approval before use. Tool search loads full tool definitions only when needed. — [Claude Code](https://code.claude.com/docs/en/mcp.md). Factory also loads connector tools only when needed. — [Factory](https://docs.factory.com/harness/connectors.md)

### Inferences
- **Catalog:** add Connected and Needs attention filters, and each service's icon and publisher. Include "Add custom MCP server".
- **Detail page before connecting:** show example coding prompts, required accounts, supported hosting, what it can read and change, setup steps, where credentials are stored, and any limits or preview status. Separate the access requested from the service and the tools the agent may use.
- **Status:** store the parts separately: **Installed**, **Connected**, **Tested** and **Available to this agent or project**. A failed connection needs a reason and one clear fix, such as Reconnect. This design follows from the steps above; no vendor uses exactly these states.
- Test a connection with a harmless read. Listing a server's tools doesn't prove that it can read the chosen project or channel.
- Popularity can help people find integrations, but a small app has too little data for its own ranking. Suggestions based on the repository may be more useful.

### Gaps
- Pages behind sign-in weren't opened. Except where a public page is cited, these descriptions come from documentation, and exact layouts weren't checked.
- None of the public pages checked explains every OAuth permission on its detail page. A list of tools isn't a list of OAuth permissions.
- No usability studies comparing these designs were found. They're established designs, but aren't proven to work better than others.

## 4. How are several accounts or instances connected, named and chosen?

### Takeaway
Workflow tools have the clearest model: **each account is a separate named connection, and each workflow step selects one**. Agent support is newer and less consistent. ChatGPT supports several accounts for some apps, each with its own permissions. Devin Bots have **Add account**, and Zapier lets an agent pass a specific connection ID. The fallback for MCP is a separately named server entry for each account.

Implemented: several named instances per service, each with its own secrets, variables and URL, a stable ID, and tools named after the instance, such as `jira_work_get_issue` (`backend/src/coding_agent/core/integrations/models.py:14-38`, `manager.py:55-62`). Missing: choosing instances per task, chat or schedule (every enabled instance's tools go to every run, `backend/src/coding_agent/main.py:149`), showing which tasks use an instance, and environments.

### Cited Findings

| Product | Several accounts and names | How one is chosen |
| --- | --- | --- |
| **Make** | Allows several connections for one app. Its example names are "Dropbox-Company" and "Dropbox-Personal". It also shows permissions and **which scenarios use each connection**. — [Make](https://help.make.com/connect-an-application) | Each module has a connection menu. **Dynamic connections (Enterprise)** choose one as the scenario runs. Everyone on the team can use its connections. |
| **n8n** | Saves credentials under editable names. Docs suggest including the app, type and purpose. A credential is tested when saved. — [n8n](https://docs.n8n.io/build/understand-workflows/create-and-edit-credentials) | Nodes select credentials. Expressions can set them while a workflow runs. **Fixed** uses one credential, while **End-user** uses the person who starts it (OAuth on Cloud Enterprise and self-hosted Enterprise). |
| **Retool** | One resource can have different credentials for each **environment**, such as production and staging. Each environment has a unique name and display color. This is for environments, not personal accounts. — [Retool](https://docs.retool.com/org-users/guides/configuration/environments) | Switching environments changes the data and credentials used. **Production is the default.** Paid plans include production and staging. Business and Enterprise can limit who uses each environment. |
| **Zapier MCP** | Uses Zapier's existing app connections, with a default for each app. — [Zapier](https://docs.zapier.com/mcp/overview/how-tools-work.md). Connections can be renamed, for example "Gmail - Marketing". — [Help](https://help.zapier.com/hc/en-us/articles/8496290788109) | In agentic mode, if the user asks for "the marketing Slack, not the support one", the agent uses `list_zapier_connections`, then passes the chosen `connection_id`. Without one, the default is used. |
| **ChatGPT** | **Some apps** support several accounts through **Connect another account**. Availability varies. — [OpenAI accounts](https://help.openai.com/en/articles/20001494-connecting-and-managing-app-accounts-in-chatgpt). Supported apps can have **different permissions for each account** if "Use for all accounts" is off. — [OpenAI permissions](https://help.openai.com/en/articles/20001495-managing-app-permissions-in-chatgpt) | Where supported, people **name the account in their request**. On 2026-09-11, OpenAI support passed on a request to control which inboxes each chat or scheduled task can use, but didn't promise it. — [Forum](https://community.openai.com/t/feature-request-support-multiple-gmail-google-workspace-account-connections-in-chatgpt-with-per-chat-and-per-scheduled-task-account-selection/1391370) Local Codex support wasn't confirmed. |
| **ChatGPT workspace connections** | An admin gives a company account a nickname that describes its access, such as "Project reporting: read access". Using and managing it are separate permissions. This is for Team Tasks and the @ChatGPT app. — [OpenAI](https://learn.chatgpt.com/docs/enterprise/shared-connections.md) | Where allowed, team owners choose an available connection for the task or app. |
| **Devin Bots** | **Add account** adds a second account for the same app. Each connection shows **whose account it uses** and its status. A bot can have its own account. — [Devin](https://docs.devin.ai/work-with-devin/bots/connections.md) | When several routes reach the **same server**, it first uses the bot's connection, then one from a member, then the organization's or enterprise's. This order doesn't explain how it chooses between two accounts with equal priority. |
| **Devin sessions** | An OAuth server uses either one shared **Organization** account or each member's **Personal** account. Devin recommends a service account for shared access. — [Devin](https://docs.devin.ai/work-with-devin/mcp.md) | The server's Access setting decides. This is shared or personal use, not a choice between several accounts. |
| **Cursor** | `mcp.json` has separately named servers, globally or for a project. Each has its own URL, environment variables and headers. — [MCP](https://docs.grok.com/build/agents-window/mcp.md) | A user can ask for a tool by name. The **Agent SDK** can use a shared account or the person who sent the message. Personal access is limited to selected teams. **It won't run unattended or fall back to the shared account.** — [Agent SDK](https://docs.grok.com/build/agents-window/agent-sdk/guides/per-user-connections.md) |
| **Claude Code** | MCP server entries have names and can be local, for a project or for a user. — [Claude Code](https://code.claude.com/docs/en/mcp.md). Support for several accounts on the same hosted Claude connector **isn't confirmed**. | The server name and tools identify the entry. An entry added in Claude Code takes priority over a claude.ai connector with the **same URL**, and the duplicate is hidden. |
| **Copilot cloud** | Supports separate personal and repository servers. Personal entries can't currently be chosen for each session. Repository docs recommend a service account. — [GitHub](https://docs.github.com/en/copilot/concepts/agents/coding-agent/mcp-and-coding-agent) | If names match, the **repository server takes priority**. |
| **Factory** | A connection belongs to one user **and one organization**. People connect again in each organization. The docs read don't describe several accounts for one app there. — [Factory](https://docs.factory.com/harness/connectors.md) | The active organization decides. Self-hosted and cloud instances stay separate when they may be different systems. MCP servers can also be [chosen for each custom droid](https://docs.factory.com/harness/mcp.md). |

- **Evidence of demand:** on 2026-08-19, one person on OpenAI's forum asked for separately named Gmail accounts, chosen for each chat and scheduled task. Two other people asked for several accounts on 2026-08-26. On 2026-08-27, the first person added that users should control which accounts each chat or task can use, instead of having them all available everywhere. On **2026-09-11**, OpenAI support said several Google accounts now work **on supported plans**. It passed on the request for per-chat and per-task controls without promising them. This shows a specific need, not how common it is. — [OpenAI forum](https://community.openai.com/t/feature-request-support-multiple-gmail-google-workspace-account-connections-in-chatgpt-with-per-chat-and-per-scheduled-task-account-selection/1391370)
- **Claude's support is unconfirmed:** Composio sells a workaround. Its page says that, as of November 2026, connecting a second Google account **replaces the first**. It also says some users have staged access to several accounts, but that this isn't officially confirmed. The official connector pages read didn't settle this. — [Composio](https://composio.dev/content/how-to-connect-multiple-gmail-accounts-to-claude-(in-2-minutes))

### Inferences
- For each connection, also store the signed-in account, owner, access level and last test.
- Let users choose connections for each agent, project or scheduled task. Show the name and account whenever the agent uses one. A default is helpful, but **an unclear choice shouldn't silently decide where a change goes**. Ask instead.
- Give the agent a list of the allowed connections' names, descriptions and opaque IDs, but never credentials. Each tool call should include `connection_id`. The app must check it against the task's allowed connections instead of trusting the model. Zapier's model is the closest documented example, but the app-side check is a recommendation.
- Before disconnecting an account, show which tasks use it, as Make does.
- Handle different environments separately from accounts, and mark production clearly. Don't copy Retool's production default for agent changes.

### Gaps
- Google is confirmed on supported plans. It's unclear which other ChatGPT apps support several accounts, whether local Codex does, or how a model decides when the user doesn't name one.
- The Cursor docs checked don't describe choosing between several hosted accounts for the same plugin. Separate `mcp.json` entries follow from its configuration model, but using the same service twice wasn't tested.

## 5. What controls limit actions and access?

### Takeaway
Products combine **read-only defaults or groups, settings for each tool, approval before changes, and limits set by the service**. No single control is enough. Saved approvals and unattended runs need extra care, and tools of unknown risk should need approval.

Implemented: write tools are labelled and told to act only when asked, and each instance can be disabled (`backend/src/coding_agent/core/integrations/base.py:69-74`, `manager.py:163`). Missing: approvals, per-tool allow or block, a read-only mode, project or channel limits, and per-task or per-schedule selection.

### Cited Findings

#### Approvals and tool permissions
- **Claude:** people can choose **Always allow, Needs approval or Blocked** for a group of tools or one tool. Groups include read-only and write/delete. — [Getting started](https://claude.com/docs/connectors/getting-started.md), [Help Center](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities)
  - **Claude Code:** an organization's `ask` rule requires approval each time, even in automatic and bypass modes, **where Claude Code loads the connector itself**. It prevents saved approval there. `blocked` hides the tool from the model. In the desktop app's local and SSH sessions, **`blocked` works but `ask` doesn't carry over**. Those sessions use their usual permission rules. — [Claude Code](https://code.claude.com/docs/en/mcp.md)
  - An MCP tool can set `anthropic/requiresUserInteraction` to always require approval. If the request can't reach a person, the call is denied. — [Claude Code](https://code.claude.com/docs/en/mcp.md)
- **ChatGPT:** options can include **Always ask, Allow read-only, Allow low-risk and Allow all**, for an app or sometimes for each account. Standard account-wide settings don't include Allow all. Approval cards describe the action. **Always allow** isn't available to managed-workspace members or for actions that need extra safety review. Saved permission doesn't replace required approval for each financial trade. — [OpenAI](https://help.openai.com/en/articles/20001495-managing-app-permissions-in-chatgpt)
  - A useful example limits saved approval to one destination: Apple Messages offers "Always allow sending to **this chat**", and users can remove it. — [OpenAI](https://learn.chatgpt.com/docs/plugins.md)
- **Codex CLI:** each MCP server can have lists of allowed and blocked tools, with blocked tools taking priority. Its approval modes are `auto`, `prompt`, `writes` and `approve`, and one tool can use a different mode. `writes` asks about **any tool not marked read-only**. — [OpenAI](https://learn.chatgpt.com/docs/extend/mcp.md?surface=cli)
- **Factory:** read-only connector tools are low risk. **Write, destructive or unknown tools are high risk.** Connector approval covers only the current action. Approval is skipped when the session allows that risk level. — [Connectors](https://docs.factory.com/harness/connectors.md). MCP approvals can be saved, but are linked to the **server's command or URL**. Reusing its name for another server requires approval again. — [MCP](https://docs.factory.com/harness/mcp.md)
- **Antigravity:** MCP tools with no rule need approval by default. Rules can cover `mcp(server/tool)`, all of one server or all MCP tools. — [Google](https://antigravity.google/docs/mcp)
- **Cursor:** MCP tools need approval by default, but this depends on Run Mode. Auto-review runs allowed tools immediately and sends others to a classifier. Enterprise admins can allow servers and limit which tools run automatically. — [Cursor MCP](https://docs.grok.com/build/agents-window/mcp.md). **In automations, connecting an MCP server exposes all its tools.** — [Cursor automations](https://docs.grok.com/build/agents-window/cloud-agent/automations.md)
- **Microsoft 365 Copilot:** read tools are always allowed. Write and delete tools appear separately, and people can review or reset their permissions. Connectors can change data with the user's approval, and nothing is sent while approval is pending. In the Researcher agent, they stay read-only. — [Microsoft, updated 2026-11-30](https://learn.microsoft.com/en-us/microsoft-365/copilot/connectors/federated-connectors-overview)

#### Limits on data and destinations
- **OAuth permissions:** Claude Code can request only chosen permissions. Its Slack example uses `channels:read chat:write search:read`. If an action needs more, people must add the permission and sign in again. — [Claude Code](https://code.claude.com/docs/en/mcp.md). These scopes limit **types of access**. This example doesn't limit access to named channels.
- **Sentry:** its MCP address can be limited to one organization or project. Tools then use it by default, and discovery tools that aren't needed are hidden. Sentry recommends limiting access to a project when possible. — [Sentry MCP](https://mcp.sentry.dev/). Devin warns that Sentry's server **isn't read-only**. It recommends a dedicated account that can reach only the needed projects. — [Devin](https://docs.devin.ai/use-cases/gallery/scheduled-sentry-remediation.md)
- **Linear:** people choose which Linear teams Devin can access when connecting. Trigger filters can also limit the teams that start work. — [Devin](https://docs.devin.ai/integrations/linear.md)
- **Slack:**
  - **Cursor:** automation triggers currently see only public channels. Send to Slack can be fixed to one channel. **Allowing any channel also adds the read access needed to find public channels.** — [Cursor](https://docs.grok.com/build/agents-window/cloud-agent/automations.md)
  - **Factory:** the Slack connector has the user's channel access. It can manage channels, so it isn't limited to messages. — [Factory](https://docs.factory.com/harness/connectors/slack-connector.md)
- **Databases:** Claude Code and Devin recommend read-only database access. — [Claude Code](https://code.claude.com/docs/en/mcp.md), [Devin](https://docs.devin.ai/work-with-devin/mcp.md). Devin documents running MongoDB's server with `--readOnly`. — [Devin](https://docs.devin.ai/work-with-devin/mcp.md)
- **PagerDuty:** with Devin, a shared app token created with client credentials is **read-only even if write permission was granted**, because changes need a user's identity. — [Devin](https://docs.devin.ai/integrations/pagerduty.md)
- **Default access:** Copilot's cloud agent has read-only GitHub access to the current repository by default. Its default Playwright server can open only local pages. These are cloud defaults, not settings for every version of Copilot. — [GitHub](https://docs.github.com/en/copilot/concepts/agents/coding-agent/mcp-and-coding-agent)

#### Unattended work
- **Claude's cloud scheduled tasks** include **all connected connectors by default**. Anthropic tells people to remove any they don't need, because the agent can use them to make changes. New runs on Anthropic's cloud normally start in auto mode, where a **classifier allows or blocks actions that would otherwise need approval**. Some actions still wait for a person, such as those matching an `ask` rule. — [Claude Code](https://code.claude.com/docs/en/routines.md)
- **Devin:** security profiles can allow only listed MCP servers. An automation can narrow this access but **can't expand it**. — [Devin](https://docs.devin.ai/product-guides/security-profiles.md)
- **Cursor:** if a server rejects an automation's credentials, the run **continues without its tools** and shows an authentication failure. — [Cursor](https://docs.grok.com/build/agents-window/cloud-agent/automations.md)
- **ChatGPT:** scheduled tasks on eligible plans can start from Gmail, Slack or GitHub events. People can filter by sender, channel or pull request. One task can't combine these events with a time schedule. — [OpenAI](https://learn.chatgpt.com/docs/automations.md)

### Inferences
- **Safe default:** allow selected read tools, ask before every change, and block tools the workflow doesn't need. Treat missing or unknown risk labels as changes. A tool's read-only label comes from its server, so it isn't proof that the tool is safe.
- Show the **service, connection name, account, exact destination and proposed content** before making a change. After approval, send exactly that. If someone saves approval, limit it to the connection, tool and, where possible, destination, and make it easy to remove.
- Apply limits at several levels: the service's permissions, the connection's allowed projects or channels, its allowed tools, the task's selected connections, and approval for actions. Lower levels can only narrow access.
- Check project and channel limits **in the app on every call**. Don't rely on prompts. If an API can't enforce a limit and the app can't check it reliably, say so instead of claiming it's enforced.
- Scheduled tasks should start with **no connections selected**. If a required connection fails, stop with a clear error. If an optional one fails, show that the result is incomplete. When nobody can approve a change, save a draft or wait. This is deliberately stricter than Claude's defaults for scheduled tasks and Cursor's for automations.
- Remove saved approval when the account, server address, command, tool definition or destination changes. Factory documents this for the command and URL; the other checks are recommendations.

### Gaps
- Most products' docs don't say whether a project or channel limit is enforced by the service, its MCP server or the agent app. Check this for each service before promising a limit.
- No product was tested. Approval behavior can vary by plan, app and session. Claude Code's desktop exception shows why each version needs checking.
- No evidence was found to compare approval rates, unwanted changes or approval fatigue.
