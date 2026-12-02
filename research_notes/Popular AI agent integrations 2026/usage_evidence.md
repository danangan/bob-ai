# Usage evidence for AI agent integrations (to 1 December 2026)

Updated 2026-12-02 against commit db54c7e: implemented items removed.

## Which services rank highest in MCP server usage and popularity data?

### Takeaway
No source found counts active connections or tool calls across services. Local tools, led by Playwright, dominate package downloads. Among account-backed services not yet implemented, Slack, Figma, Supabase and Google Workspace are strongest, but each leans on fewer measures or weaker ones.

Implemented, so removed below: Notion, Linear, Sentry, Context7, Atlassian (Jira and Confluence) (`backend/src/coding_agent/core/integrations/registry.py:10-17`), and GitHub as built-in tools (`backend/src/coding_agent/core/agent/tools.py:56-95`).

### Cited Findings
**What each measure counts**

| Measure | Counts | Type and reliability |
|---|---|---|
| npm, PyPI | Package downloads, not people, connections or tool calls | Measured, but a proxy. Misses vendor-hosted servers that need no package. Automated installs can't be separated |
| Docker pulls | All-time pulls of an image | Measured, but a proxy. Favors older images. Only 100 of 244 repositories were available |
| Claude directory score, via mcptop | An undefined "popularity" score, stated not to be installs or usage | Popularity signal, republished by a third party. Covers hosted connectors |
| PulseMCP | Estimated visitors *or* package downloads | Modeled. Partly built on public data, so not independent of npm or PyPI |
| Smithery `useCount` | Not defined in the API response | Unclear. Incomplete sample, not a ranking |
| GitHub stars | Accounts that starred a repository | Popularity signal. Some stars cover a whole product |
| Surveys | What respondents report | Self-reported or opinion |

**npm downloads, 1-30 November 2026 (retrieved 1 December).** These packages were chosen by hand, so this orders the packages checked, not all of npm. Not every publisher was checked, so a package here isn't necessarily official.
- `@playwright/mcp`: 44,071,267 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@playwright/mcp)
- `chrome-devtools-mcp`: 9,962,079 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/chrome-devtools-mcp)
- `mcp-remote`: 7,153,303 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/mcp-remote)
- `@modelcontextprotocol/server-filesystem`: 5,411,993 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@modelcontextprotocol/server-filesystem)
- `@modelcontextprotocol/server-memory`: 1,262,126 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@modelcontextprotocol/server-memory)
- `@supabase/mcp-server-supabase`: 955,945 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@supabase/mcp-server-supabase)
- `@azure/mcp`: 815,254 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@azure/mcp)
- `@zereight/mcp-gitlab`: 814,965 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@zereight/mcp-gitlab)
- `@modelcontextprotocol/server-slack`: 755,151 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@modelcontextprotocol/server-slack)
- `@azure-devops/mcp`: 706,766 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@azure-devops/mcp)
- `mongodb-mcp-server`: 634,625 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/mongodb-mcp-server)
- `figma-developer-mcp`: 617,663 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/figma-developer-mcp)
- `firecrawl-mcp`: 614,461 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/firecrawl-mcp)
- `@modelcontextprotocol/server-postgres`: 575,563 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@modelcontextprotocol/server-postgres)
- `@launchdarkly/mcp-server`: 455,563 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@launchdarkly/mcp-server)
- `@perplexity-ai/mcp-server`: 423,550 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@perplexity-ai/mcp-server)
- `@softeria/ms-365-mcp-server`: 384,257 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@softeria/ms-365-mcp-server)
- `@netlify/mcp`: 278,872 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@netlify/mcp)
- `@hubspot/mcp-server`: 269,374 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@hubspot/mcp-server)
- `@shopify/dev-mcp`: 251,291 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@shopify/dev-mcp)
- `slack-mcp-server`: 243,322 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/slack-mcp-server)
- `@brave/brave-search-mcp-server`: 205,961 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@brave/brave-search-mcp-server)
- `exa-mcp-server`: 195,390 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/exa-mcp-server)
- `@stripe/mcp`: 109,737 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@stripe/mcp)
- `@salesforce/mcp`: 97,872 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@salesforce/mcp)
- `@circleci/mcp-server-circleci`: 94,168 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@circleci/mcp-server-circleci)
- `tavily-mcp`: 91,760 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/tavily-mcp)
- `@modelcontextprotocol/server-gdrive`: 22,510 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@modelcontextprotocol/server-gdrive)
- `@cloudflare/mcp-server-cloudflare`: 6,508 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@cloudflare/mcp-server-cloudflare)
- `@paypal/mcp`: 4,324 — [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@paypal/mcp)

Older packages marked deprecated on npm, so their counts don't show demand for a maintained server: [Slack](https://registry.npmjs.org/@modelcontextprotocol%2fserver-slack/latest), [Postgres](https://registry.npmjs.org/@modelcontextprotocol%2fserver-postgres/latest), [Puppeteer](https://registry.npmjs.org/@modelcontextprotocol%2fserver-puppeteer/latest).

**PyPI downloads, `last_month` as returned on 1 December 2026.** Also chosen by hand. The API returns a recent period without start and end dates.
- `mcp-server-fetch`: 947,549 — [pypistats](https://pypistats.org/api/packages/mcp-server-fetch/recent)
- `mcp-server-time`: 629,252 — [pypistats](https://pypistats.org/api/packages/mcp-server-time/recent)
- `postgres-mcp`: 550,163 — [pypistats](https://pypistats.org/api/packages/postgres-mcp/recent)
- `mcp-server-git`: 455,131 — [pypistats](https://pypistats.org/api/packages/mcp-server-git/recent)
- `mcp-grafana`: 430,338 — [pypistats](https://pypistats.org/api/packages/mcp-grafana/recent)
- `awslabs-aws-documentation-mcp-server`: 367,431 — [pypistats](https://pypistats.org/api/packages/awslabs-aws-documentation-mcp-server/recent)
- `awslabs-aws-api-mcp-server`: 337,337 — [pypistats](https://pypistats.org/api/packages/awslabs-aws-api-mcp-server/recent)
- `mcp-clickhouse`: 321,913 — [pypistats](https://pypistats.org/api/packages/mcp-clickhouse/recent)
- `workspace-mcp`: 301,892 — [pypistats](https://pypistats.org/api/packages/workspace-mcp/recent)
- `awslabs-cloudwatch-mcp-server`: 253,693 — [pypistats](https://pypistats.org/api/packages/awslabs-cloudwatch-mcp-server/recent)
- `pagerduty-mcp`: 197,576 — [pypistats](https://pypistats.org/api/packages/pagerduty-mcp/recent)
- `dbt-mcp`: 96,570 — [pypistats](https://pypistats.org/api/packages/dbt-mcp/recent)
- `snowflake-labs-mcp`: 50,280 — [pypistats](https://pypistats.org/api/packages/snowflake-labs-mcp/recent)

**Docker `mcp/*` all-time pulls, retrieved 1 December 2026, about 21:49 UTC.** Order holds only within the 100 repositories retrieved.
- Local or utility: playwright 3,059,543; fetch 2,018,457; time 1,116,783; duckduckgo 1,075,250 — [Docker Hub API](https://hub.docker.com/v2/repositories/mcp/?page_size=100)
- Services: grafana 1,254,252; kubernetes 473,889; slack 319,815; brave-search 309,188; redis 184,509; firecrawl 158,731; gitlab 87,946; perplexity-ask 83,298; azure 80,210; elasticsearch 50,805; stripe 48,627; circleci 42,771 — [Docker Hub API](https://hub.docker.com/v2/repositories/mcp/?page_size=100)

**Claude connector directory, score dated 1 December 2026.** Republished daily by mcptop, which isn't affiliated with Anthropic. mcptop says the score is "not installs or usage" — [mcptop](https://mcptop.com/?range=all)
- Ranks 1-13: Google Drive 25,119; Gmail 24,643; Google Calendar 24,428; Canva 23,534; Microsoft 365 22,968; Figma 22,927; Slack 22,912; HubSpot 22,247; Asana 22,241; monday.com 22,167 — [mcptop API](https://mcptop.com/api/servers/claude)
- Others: Supabase #17 (20,535); Shopify #18 (20,405); Miro #19 (20,392); Vercel #20 (20,282); Zapier #28 (19,721); Airtable #34 (19,409); ClickUp #35 (19,390); Datadog #37 (19,343); Stripe #43 (19,228); Cloudflare #47 (19,128); BigQuery #49 (19,085); Firecrawl #50 (19,074); Postman #62 (18,778); Snowflake #65 (18,598) — [mcptop API](https://mcptop.com/api/servers/claude)

**PulseMCP weekly estimates, page fetched 1 December 2026.** It listed 21,490 servers. These come from the first 42, sorted by "Recommended", and were extracted by a page-reading model. A service not listed here may still have a high estimate.
- Local or utility: Playwright 5.5m; Storybook 3.7m; Chrome DevTools 2.9m; Filesystem 1.2m — [PulseMCP](https://www.pulsemcp.com/servers)
- Services: Stripe 226k; Supabase 212k; Figma 206k (Figma Context, a separate listing, 126k); GitLab 186k; Perplexity 172k; MongoDB 165k; Slack 134k; PostgreSQL 112k; HubSpot 105k; Firecrawl 95.5k; Grafana 93.4k — [PulseMCP](https://www.pulsemcp.com/servers)
- It defines the figure as an estimate of "visitors or package downloads", from public data, social signals "and more" — [PulseMCP Notion page](https://www.pulsemcp.com/servers/notion)

**Smithery individual counts, retrieved 1 December 2026. Not a ranking.** Brave Search 87,579; Gmail 57,738; Google Sheets 56,138; Google Calendar 15,718; Slack 12,110; Exa 9,181; Google Drive 8,102; BigQuery 6,986 — [Smithery API](https://registry.smithery.ai/servers?pageSize=100&page=1)
- The largest value in the sample was `pipeworx/gateway` at 419,019, marked unverified — [Smithery API](https://registry.smithery.ai/servers?pageSize=100&page=1)

**Official MCP Registry (counts listings, not use).** A third-party monitor reported 78,944 entries in November 2026, 53,992 of them with a remote. It checked 51,038 remote servers: 58.2% answered both `initialize` and `tools/list`, 30.5% returned 401 or 403, and 10.9% gave no MCP answer — [Lowdown](https://dev.to/lowdown/what-51038-mcp-servers-answered-in-november-2026-1p17)

**GitHub stars, logged-out API, retrieved 1 December 2026 (popularity signal)**
- `ChromeDevTools/chrome-devtools-mcp`: 60,051 — [GitHub](https://github.com/ChromeDevTools/chrome-devtools-mcp)
- `microsoft/playwright-mcp`: 40,376 — [GitHub](https://github.com/microsoft/playwright-mcp)
- `googleapis/mcp-toolbox`: 17,027 — [GitHub](https://github.com/googleapis/mcp-toolbox)
- `GLips/Figma-Context-MCP`: 16,352 — [GitHub](https://github.com/GLips/Figma-Context-MCP)
- `firecrawl/firecrawl-mcp-server`: 7,962 — [GitHub](https://github.com/firecrawl/firecrawl-mcp-server)
- `grafana/mcp-grafana`: 3,716 — [GitHub](https://github.com/grafana/mcp-grafana)
- `supabase/mcp`: 3,032 — [GitHub](https://github.com/supabase/mcp)
- `mongodb-js/mongodb-mcp-server`: 1,167 — [GitHub](https://github.com/mongodb-js/mongodb-mcp-server)

**Another composite list.** MCP Morning, dated 1 December 2026, says it uses weekly npm and PyPI downloads, stars and forks. The fetched page didn't give its weights. It reuses the same public data, so it isn't independent confirmation — [MCP Morning](https://mcpmorning.com/mcp/)

### Inferences
This ranking is a judgment, not a computed score. It groups services by how well the different kinds of measure agree. The raw numbers use different units and can't be added together. Order within a group isn't significant. All evidence is dated November to 1 December 2026, except the December 2025 Pragmatic Engineer mentions.

| Group | Service | Supporting evidence | Main weakness |
|---|---|---|---|
| 2: strong | Slack | Claude #8; Docker 320k; Pulse 134k | The larger npm package (755k) is deprecated. `slack-mcp-server` (243k) is third-party |
| 2: strong | Figma | Claude #7; Pulse 206k; named by Pragmatic Engineer | The npm count (618k) and 16k stars belong to a third-party project |
| 2: strong | Supabase | npm 956k; Claude #17; Pulse 212k | Pulse may reflect the same downloads |
| 2: strong | Google Workspace | Claude #1-3; high Smithery counts; PyPI `workspace-mcp` 302k | Developer demand is less clear. The Claude audience is broader |
| 3: mixed or narrower | Grafana | Docker 1.25M; PyPI 430k; Pulse 93k | Not in the Claude top 65. Pulls are all-time |
| 3: mixed or narrower | GitLab | npm 815k; Docker 88k; Pulse 186k | The npm package is third-party. Not in the Claude top 65 |
| 3: mixed or narrower | Microsoft 365 | Claude #6; npm 384k | The npm package is third-party |
| 3: mixed or narrower | MongoDB, Postgres | MongoDB: npm 635k, Pulse 165k. Postgres: PyPI `postgres-mcp` 550k, Pulse 112k | Can connect to a local database, so downloads don't show a hosted account |
| 3: mixed or narrower | Stripe | Pulse 226k; Claude #43; npm 110k; Docker 49k | Pulse and npm differ widely |

### Gaps
- **Glama:** its API needs a key, so it wasn't used. The public listing pages weren't reviewed.
- **Docker:** Docker Hub requires sign-in beyond the first 100 of 244 repositories. No attempt was made to get around that. The sort order isn't known, so the missing 144 could include high counts. `signatures` was left out because it isn't an integration.
- **Smithery:** five pages returned 500 rows but only 262 unique servers, against a reported 20,743. Search by name returned HTTP 500, so a missing service says nothing about its use. The website listing fetched showed 215 servers, which wasn't reconciled with the API total.
- **Registry:** this research's own count stopped at its 400-page cap (40,000 entries). Duplicates and the `version=latest` filter weren't checked, so it isn't used as a server count. "Entries" in the Lowdown report may not mean unique services.
- **mcptop:** the score formula wasn't found, and `/methodology` returned 404. Its API returned a count of 14,336, which doesn't match the 2,623 connectors in a search summary. The API may include other entry types, so neither is used as the directory's size. Ranks were read only to #65.
- **Hosted servers:** no public per-service usage counts were found for servers such as Linear's. Low or missing package counts don't show low use.
- **Method note:** the first star lookup used `gh api`, which sent the stored GitHub credential. GitHub rejected all 42 requests (401). The star counts came from logged-out requests, and `gh` wasn't used again.

## What do developer surveys from 2025-2026 and vendor usage reports say?

### Takeaway
Surveys show that coding agents and MCP are widely adopted. None of the pages read gives a counted ranking of connected services. Postman publishes real usage data, but only for its own server.

### Cited Findings
**Self-reported surveys**
- **Postman 2026:** 8,953 respondents. 55.6% are experimenting with MCP or using it in production, including 23.8% in production. The post doesn't give the base for these percentages or the survey dates — [Postman blog](https://blog.postman.com/the-2026-state-of-the-api-report-agents-are-in-production-and-most-apis-arent-ready/)
- **Stack Overflow 2026, AI page:** the extraction reported 66% for coding assistants and agents, but didn't give the base. It found no MCP or integration figures — [Stack Overflow AI](https://survey.stackoverflow.co/2026/ai)
- **Stack Overflow 2026, general database use (not agent connections):** PostgreSQL 57.9%, SQLite 42.1%, MySQL 35.1%, Redis 28.3%, MongoDB 19.0%. The base wasn't stated — [Stack Overflow technology](https://survey.stackoverflow.co/2026/technology)

**Older practitioner evidence (9 December 2025)**
- Input came from 46 engineers who build or use MCP servers at work. The free text doesn't say how they were chosen. Linear, Figma, Sentry, Notion, Confluence, Playwright and Context7 are named without counts — [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/mcp-deepdive)
- FastMCP's creator said internal use far outpaces public use. He estimated "perhaps 10" heavily used servers from major developer-facing companies. This is opinion, not measurement — [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/mcp-deepdive)

**Measured vendor usage**
- **Postman's own MCP server, May to October 2026:** monthly agent requests rose from 627K to 2.08M, and monthly users from 14.7K to 32.8K. There's no comparison with other services — [Postman report](https://www.postman.com/state-of-api/2026/)

### Inferences
- MCP adoption and general database use are useful background, but neither shows which service people connect to an agent.
- If internal servers are used as heavily as that practitioner says, support for custom MCP servers could matter as well as built-in integrations. This evidence doesn't measure the size of that demand.

### Gaps
- **JetBrains:** its State of Developer Ecosystem 2026 page returned 403, and the CI/CD report didn't load. Only a search summary was read. **Unverified:** it says 28% of organizations use MCP or agent skills to access CI/CD, from the [JetBrains CI/CD report](https://www.jetbrains.com/pages/state-of-cicd2026/). Don't treat this as a confirmed finding.
- **GitHub:** a search summary of [Octoverse 2026](https://github.blog/news-insights/octoverse/octoverse-commits-pushes-reach-new-highs-in-2026-as-developers-build-with-agents/) mentioned no ranking of connected services. The report itself wasn't read.
- **Stack Overflow:** the pages read gave no figures for Notion, Linear, Slack or similar tools. The full dataset wasn't checked.
- **Other vendors:** one search for Cursor, Claude, Vercel, Composio and Zapier usage data found no first-party ranking by service. That doesn't prove none exists.

## What do studies or telemetry say about the MCP servers and tools that agents really use?

### Takeaway
No cross-service telemetry of agent tool calls was found. The largest study read uses downloads as a proxy. It shows that use is highly concentrated, but the text read names no top services.

### Cited Findings
- **Scope:** a 2026 preprint studied 177,436 tools in 19,388 servers. Only 3,854 servers, with 42,498 tools, matched download data. It covers November 2024 to February 2026, collected on 1 March 2026 — [arXiv 2603.23802](https://arxiv.org/html/2603.23802v1)
- **Method:** it counts installs, not tool calls, and treats each server install as one use of every tool on that server. It leaves out remote-hosted servers and private tools — [arXiv 2603.23802](https://arxiv.org/html/2603.23802v1)
- **Concentration:** the top 1% of servers account for 79.3% of npm downloads (13 servers) and 42.9% of PyPI downloads — [arXiv 2603.23802](https://arxiv.org/html/2603.23802v1)
- **Type:** IT tools account for about 90% of downloads. Action tools rose from 27% to 65% of downloads between November 2024 and February 2026 — [arXiv 2603.23802](https://arxiv.org/html/2603.23802v1)
- **What apps contain:** another preprint studied 1,723 open-source MCP apps, with repository searches up to 11 June 2026. It uses static analysis, and the extraction found no ranking of connected servers — [arXiv 2607.25635](https://arxiv.org/html/2607.25635v1)

### Inferences
- A few outliers can drive download totals, so a service's position among similar services matters more than its share of all downloads.
- Because the larger study leaves out hosted servers, it can't show that services used mainly through hosted connectors have low demand.

### Gaps
- One search for cross-service telemetry from Datadog, Netskope, Cloudflare, Zuplo and Okta found none. It wasn't exhaustive, and the vendors' sites weren't searched one by one.
- Both papers are preprints, read through a page-reading model rather than checked line by line. The 2603.23802 extraction also found inconsistent figures within that paper for US share, general-purpose share and geography sample size, so those aren't used.

## Where do the measures agree and disagree, and which numbers are inflated?

### Takeaway
Package and modeled lists agree that local browser tools lead. The Claude directory instead favors hosted workplace services. Downloads can be inflated by automation, but no source read shows how much of any total comes from CI.

### Cited Findings
**November 2026 average daily npm downloads**
- Playwright: 1,829,567 on weekdays and 627,817 on weekends (ratio 0.34) — [npm API](https://api.npmjs.org/downloads/range/2026-11-01:2026-11-30/@playwright/mcp)
- Supabase: 35,714 and 22,882 (0.64) — [npm API](https://api.npmjs.org/downloads/range/2026-11-01:2026-11-30/@supabase/mcp-server-supabase)
- Chrome DevTools: 391,686 and 192,962 (0.49), with a one-day peak of 922,326 on 24 November — [npm API](https://api.npmjs.org/downloads/range/2026-11-01:2026-11-30/chrome-devtools-mcp)

**Differences between sources**
- **Playwright:** npm's monthly total averages about 10.3M a week ([npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@playwright/mcp)). PulseMCP estimates 5.5m ([PulseMCP](https://www.pulsemcp.com/servers)) and MCP Morning lists 9.1M ([MCP Morning](https://mcpmorning.com/mcp/)). Their periods and methods may differ.
- **Notion and Supabase:** npm averages about 283k and 223k a week ([npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@notionhq/notion-mcp-server), [npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@supabase/mcp-server-supabase)). PulseMCP gives 262k and 212k ([PulseMCP](https://www.pulsemcp.com/servers)).
- **Stripe:** PulseMCP estimates 226k a *week* ([PulseMCP](https://www.pulsemcp.com/servers)), but the npm package has 109,737 downloads a *month* ([npm API](https://api.npmjs.org/downloads/point/2026-11-01:2026-11-30/@stripe/mcp)).
- **Grafana:** high Docker pulls ([Docker Hub API](https://hub.docker.com/v2/repositories/mcp/?page_size=100)), but not in the first 65 Claude directory entries ([mcptop API](https://mcptop.com/api/servers/claude)).
- **PostHog:** its 41,273 stars are for the main product repository ([GitHub](https://github.com/PostHog/posthog)). The separate MCP repository has 152 ([GitHub](https://github.com/PostHog/mcp)).

### Inferences
- The similar Notion and Supabase figures fit PulseMCP's stated use of download data. They shouldn't count as two independent votes.
- Stripe's gap could come from hosted use, page visits or the model. The sources don't show which.
- Lower weekend downloads fit workday activity, which could be people or CI. **The weekday pattern can't separate them.** The Chrome DevTools peak is unexplained and shouldn't be put down to CI.
- Starting an `npx` or `uvx` server can download it again, and local caches can hide later use. Downloads could therefore overstate or understate use. That's a general caution and wasn't measured here.
- Playwright, Chrome DevTools, filesystem, memory, time, Git and fetch generally work without a service account. Their counts show demand for local abilities, not for account integrations. `mcp-remote` is a bridge to remote servers, and its downloads can't be assigned to any one service.
- Claude directory scores may reflect a broad audience as well as coding users. Position, listing age and vendor promotion could also affect them, but none of that was measured.

### Gaps
- No source read separates CI, bots, repeat installs or unique users in the per-service download counts.
- No independent measure was found for hosted connections, so a precise overall order isn't justified.

## Which categories are in demand, and which services lead each one?

### Takeaway
There's evidence in every category below except feature flags, where it rests on one download count. No source measures demand across categories on one scale, so these are **leaders among the services checked**, not market shares.

### Cited Findings
The first section links the source for each figure, except Postman's, which is linked here.

| Category | Leading candidates | Evidence | Confidence in the leader |
|---|---|---|---|
| Issue tracking, excluding Jira and Linear | Asana | Claude #11 | One measure only |
| Chat | Slack | Claude #8; Docker 320k | Medium. Discord and Teams weren't compared evenly |
| Design | Figma for UI work; Canva in the broader directory | Figma: Claude #7, Pulse 206k. Canva: Claude #4 | Medium for coding |
| Observability | Grafana for dashboards and metrics | Grafana: Docker 1.25M, PyPI 430k. Datadog: Claude #37 | Medium. No single leader, because the measures disagree |
| Backend platforms and databases | Supabase as a hosted platform; Postgres and MongoDB as databases | Supabase: npm 956k. MongoDB: npm 635k. Postgres: PyPI 550k and 57.9% general use | Medium. These are different products, so this isn't a direct ranking |
| Email, files and calendar | Google Workspace; Microsoft 365 | Google: Claude #1-3. Microsoft 365: Claude #6 | High for the Claude directory only. Low for coding agents |
| Code hosting, excluding GitHub | GitLab; Azure DevOps | GitLab (third-party): npm 815k. Azure DevOps: npm 707k | Medium. Azure DevOps also covers other work |
| Cloud and deployment | Azure and AWS for cloud; Vercel and Netlify for deployment | Azure: npm 815k. AWS API: PyPI 337k. Vercel: Claude #20. Netlify: npm 279k | Low. Product scope and registries differ |
| Web search and scraping | Brave, Perplexity and Exa for search; Firecrawl for scraping | Brave: Docker 309k. Perplexity: npm 424k. Exa: npm 195k. Firecrawl: npm 614k | Low to medium. No single search leader |
| Payments | Stripe | Pulse 226k; npm 110k; Claude #43 | Medium among those checked. Few rivals were checked, and the size of demand is uncertain |
| CRM and support | HubSpot for CRM; Intercom for support | HubSpot: Claude #10, npm 269k. Intercom: Claude #14 (tied) | Medium overall. Low relevance evidence for coding |
| API development and CI | Postman; CircleCI | [Postman](https://www.postman.com/state-of-api/2026/): 32.8K monthly users of its own server. CircleCI: npm 94k | Low. Too few services compared |
| Feature flags | LaunchDarkly | npm 456k | Low. One measure, no comparison |

- Claude directory ranks and scores — [mcptop API](https://mcptop.com/api/servers/claude)
- PulseMCP estimates — [PulseMCP](https://www.pulsemcp.com/servers)
- Docker pulls — [Docker Hub API](https://hub.docker.com/v2/repositories/mcp/?page_size=100)

### Inferences
- **First to consider:** Slack and Figma, which combine usage or popularity signals with clear coding uses. Both still need a check of which server to support, since some counts belong to deprecated or third-party packages.
- **Next:** Supabase and Grafana for teams that use them, and GitLab for teams not on GitHub. Google Workspace ranks highest in the Claude directory, but check that coding-agent users want it before moving it up.
- Local browser automation has strong demand signals, but it's a local ability, not an account integration. Treat it as a separate product decision.
- This order also weighs coding relevance, which is a judgment. The evidence doesn't cover build effort, security, API limits or what this product's own users want.

### Gaps
- Packages, images and stars were checked for selected services only, so a missing service doesn't mean low demand.
- No source gives category totals or market shares on a comparable basis. Measuring the product's own opt-in integration requests would answer the build-order question more directly.
