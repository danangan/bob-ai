# Work and collaboration tool APIs with pasted credentials

Updated 2026-12-02 against commit db54c7e: implemented items removed.

Sources were read 1-2 December 2026. Each service has its own section that answers all six key questions. "Search excerpt" means an official page refused automated reads, so the fact comes from a search summary of that page: weaker evidence that needs checking before implementation. No API was called.

## Notion

Implemented: search, get page as Markdown, list data source rows, list and add comments, create a page under a page (`backend/src/coding_agent/core/integrations/notion.py:106-176`). Missing: editing page content, updating properties such as status, and creating rows in a data source.

### Cited Findings
- **Create and edit:** `POST /v1/pages` with `markdown`, and `PATCH /v1/pages/{page_id}/markdown`. Partly matching `update_content` edits still apply, and skipped edits appear in `warnings`. If nothing matches, the call returns `validation_error`. v2 is available on older API versions too. v1 will be retired on every version with at least three months' notice, but no date is set. — [Markdown guide](https://developers.notion.com/guides/data-apis/working-with-markdown-content)
- **Create location and properties:** the `parent` of `POST /v1/pages` can be a `page_id`, `database_id` or `data_source_id`. — [Create a page](https://developers.notion.com/reference/post-page). Update properties, including status, with `PATCH /v1/pages/{page_id}` and `properties`. — [Update page](https://developers.notion.com/reference/patch-page)
- **Errors:** use the stable `code`, such as `unauthorized` (401), `restricted_resource` (403) or `object_not_found` (404, also used for unshared content). A write can save and still return 503, so check before retrying it. — [Status codes](https://developers.notion.com/reference/status-codes)

### Inferences
- Pages and comments may contain prompt injection. Keep reading and writing as separate tools and confirm edits.

## Confluence Cloud

Implemented: CQL search, get page, list footer and inline comments, create page, add footer comment (`backend/src/coding_agent/core/integrations/confluence.py:118-198`). Missing: updating existing pages, and a tested scoped-token search path.

### Cited Findings
- **Update page:** `PUT /pages/{id}` requires `id status title body version`, scope `write:page:confluence`. Set `version.number` to the current number plus one (1 for a draft). 409 is a listed response. — [v2 spec](https://dac-static.atlassian.com/cloud/confluence/openapi-v2.v3.json)

### Inferences
- Prefer `storage` (XHTML-based) to ADF for small edits, but don't turn a page into Markdown and back: macros could be lost. Markdown isn't one of the body formats in the specification.

### Gaps
- Whether the v1 search path works through the gateway with a scoped token is unverified.

## Slack

### Takeaway
**Practical with limits.** It works if the user creates an internal app in their own workspace and pastes its token. Live search from a desktop app needs a user token. Don't ship a shared or templated Slack app with a commercial product without Slack's authorisation.

### Cited Findings
- **Tokens:** bot tokens start with `xoxb-` and act as the app. User tokens start with `xoxp-`, see what the user can see and write as that user. Token rotation can't be turned off once it's on. — [Tokens](https://docs.slack.dev/authentication/tokens)
- **Request format:** methods are at `https://slack.com/api/METHOD`, with `Authorization: Bearer xox...`. Results have `ok`, with `error` on failure. A call can also return `ok: true` with a `warning`. — [Web API](https://docs.slack.dev/apis/web-api); [search.messages](https://docs.slack.dev/reference/methods/search.messages)
- **Real-time Search (recommended):** `POST assistant.search.context` takes `query`, `channel_types`, `content_types`, `before`, `after`, `limit` (maximum 20), `cursor` and `sort`. The number of pages is capped. If more results remain, the last page has `page_limit_reached: true`. — [Method](https://docs.slack.dev/reference/methods/assistant.search.context)
- **Real-time Search access:** outside Slack it needs a user token. A bot token also needs an `action_token` from a Slack event. At least `search:read.public` is required. `.private`, `.im` and `.mpim` are user-token only. It's only for directory-published and internal apps. The guide says to get the user token through OAuth. Semantic search needs a paid plan with AI search turned on. — [Guide](https://docs.slack.dev/apis/web-api/real-time-search-api)
- **Older search:** `GET search.messages` needs a user token with `search:read`. It takes `query`, `count` (maximum 100) and `page` or `cursor` (start with `*`). Matches include `channel`, `ts`, `text`, `user` and `permalink`. It's marked legacy and is Tier 2. — [Method](https://docs.slack.dev/reference/methods/search.messages)
- **List channels:** `GET conversations.list` (Tier 2) takes `types`, `cursor`, `limit` (under 1,000) and `exclude_archived`, which filters after each page is fetched. Scopes by channel type are `channels:read`, `groups:read`, `im:read` and `mpim:read`. — [Method](https://docs.slack.dev/reference/methods/conversations.list)
- **Read a channel:** `GET conversations.history` takes `channel`, `oldest`, `latest`, `cursor` and `limit` (maximum 999). A bot must be a member. A user token can read all public channels and the user's private ones. Scopes by channel type are `channels:history`, `groups:history`, `im:history` and `mpim:history`. — [Method](https://docs.slack.dev/reference/methods/conversations.history)
- **Read a thread:** `GET conversations.replies` takes `channel`, `ts`, `cursor` and `limit`. — [Method](https://docs.slack.dev/reference/methods/conversations.replies)
- **Post or reply:** `POST chat.postMessage` needs `chat:write` and `channel`. Replies use the parent's `thread_ts`. `text` is Slack mrkdwn, not Markdown. `markdown_text` accepts Markdown, up to 12,000 characters, and can't be combined with `text` or `blocks`. — [Method](https://docs.slack.dev/reference/methods/chat.postMessage)
- **Limits:** set per method, workspace and app: Tier 1 is 1+, Tier 2 20+, Tier 3 50+ and Tier 4 100+ a minute. Posting is about one message a second per channel. HTTP 429 includes `Retry-After`. — [Rate limits](https://docs.slack.dev/apis/web-api/rate-limits)
- **Search limits:** `assistant.search.context` allows 10+ requests a minute for most teams (up to 400+ for larger ones) and 10 a minute per user. Sustained use can also hit daily limits. — [Method](https://docs.slack.dev/reference/methods/assistant.search.context)
- **Install and expiry:** the app settings have an "Install to Workspace" button. — [Quickstart](https://docs.slack.dev/app-management/quickstart-app-settings). Access tokens don't expire unless rotation is on. With rotation, they expire every 12 hours. — [Token rotation](https://docs.slack.dev/authentication/using-token-rotation)
- **History limits:** since 29 May 2025, new commercially distributed apps that aren't in the Marketplace, and new installs of existing ones, get 1 request a minute and 15 messages for `history` and `replies`. Internal customer-built apps keep 50+ requests a minute. Their stated maximum of 1,000 conflicts with the method page's 999, so use 999 at most. — [Changelog](https://docs.slack.dev/changelog/2025/05/29/rate-limit-changes-for-non-marketplace-apps)
- **Distribution terms (effective 10 October 2025):** commercial distribution needs a separate agreement, usually through the Marketplace. It includes free apps connected to a paid product, and custom apps or **templates** that connect to other products. Apps and connected products made only for one third party are exempt. — [API Terms](https://slack.com/terms-of-service/api)
- **AI and data terms:** providers of apps for other organisations can't train an LLM on API data, can't bulk export messages or files unless expressly allowed, and need the organisation's authorisation. Real-time Search can't be used for background scraping, and third-party providers can't keep persistent copies or indexes. — [API Terms](https://slack.com/terms-of-service/api). The Developer Policy also bans using Data to train an LLM. — [Developer Policy](https://docs.slack.dev/developer-policy). Slack describes giving search results to an LLM as context as an intended use. — [Guide](https://docs.slack.dev/apis/web-api/real-time-search-api)

### Inferences
- These terms restrict LLM training, not all LLM use. That differs from [third-party legal commentary](https://natlawreview.com/article/salesforce-locks-down-slack-data-time-review-your-slack-api-terms) seen only in a search summary, which described a broad LLM ban.
- A user's own app, for their own organisation, is the closest fit. If the agent is paid or connects to a paid product, giving users an app manifest may count as distributing a template. Get this checked before shipping one.
- Minimum read setup without search: a bot token with `channels:read` and `channels:history`, invited only to chosen channels. Add `chat:write` for posting. Make private channels and DMs opt-in.
- A user token is needed for desktop search, but has much wider access and posts as the user. Use a separate bot token for posting.
- Messages can contain prompt injection. Don't store or index search results, and confirm posts.
- Store one token per workspace. Org-level tokens may also need a `team_id`.

### Gaps
- **User-token setup is the main open question.** The quickstart covers installing an app to your own workspace. The official pages read didn't confirm that the resulting user token can be copied without an OAuth callback. The Real-time Search guide only describes OAuth. Test this before promising search.
- Admin approval rules weren't checked.

## GitLab (GitLab.com and self-managed)

Implemented: `backend/src/coding_agent/core/integrations/gitlab.py:139-237` has issue and MR tools, but commit 74f631b removed it from `registry.py`, so users can't add it. Missing: the whole integration as a usable service.

### Takeaway
**Practical, and the closest fit to a coding agent.** Fine-grained personal access tokens are generally available from GitLab 19.2, and can be limited by project, resource and action. Support legacy tokens too, for older servers, but group owners and administrators can now restrict them.

### Cited Findings
- **Fine-grained token:** avatar > Edit profile > Access > Personal access tokens > Generate token > Fine-grained token. Available on every tier, on GitLab.com, Self-Managed and Dedicated: beta in 18.10, generally available in 19.2. Both the token and its owner must be allowed to do each action. — [Fine-grained tokens](https://docs.gitlab.com/auth/tokens/fine_grained_access_tokens/) ([source read](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens.md))
- **Legacy token:** the same menu has Legacy token. If no date is entered, it expires after 365 days. That's also the default maximum, though administrators can change the maximum or stop requiring an expiry date. Extending the maximum to 400 days needs a feature flag that's off by default. — [PAT source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/profile/personal_access_tokens.md). Fine-grained tokens also default to 365 days, with the same default maximum. — [Fine-grained source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens.md)
- **Legacy scopes:** `read_api` for reading and `api` for full API read and write access. `read_user` covers the user's profile. — [Scopes source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/security/tokens/access_token_scopes.md)
- **Enforcement isn't the same everywhere:** — [Fine-grained source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens.md)
  - **Top-level group:** after the owner's chosen date, legacy personal tokens can't access that group's resources. Users can still create them.
  - **Self-managed instance:** after the administrator's chosen date, users can't create or rotate legacy tokens. Existing ones work until they expire.
  - Service account, group and project tokens are exempt. These dates are set by each group or instance. The pages read don't give a date for removing legacy tokens everywhere.
- **Enforcement conflict:** the page's introduction says existing legacy tokens can't access resources after the date. Its self-managed section says they work until they expire. The notes above use the more specific sections. — [Source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens.md)
- **Enforcement error:** the group error lists the missing permissions, for example `Access denied: This operation requires a fine-grained personal access token with the following project permissions: [Project: Read].` — [Source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens.md)
- **Group tokens:** on GitLab.com they need Premium or Ultimate, and aren't available in trials. — [Source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/group/settings/group_access_tokens.md)
- **Request format:** the base URL is `{instance}/api/v4`. — [REST source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/_index.md). `PRIVATE-TOKEN: <token>` is recommended, and `Authorization: Bearer <token>` also works. — [Authentication source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/authentication.md). v4 is the major version, set in the path. — [REST source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/_index.md)
- **Search:** `GET /search`, `/groups/:id/search` or `/projects/:id/search`, with `scope` and `search`. Global scopes include `projects`, `issues`, `work_items` and `merge_requests`. Some scopes, such as code (`blobs`), can need advanced or exact code search. Advanced search returns up to 10,000 results. — [Search source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/search.md). Fine-grained tokens need a user-level `Use` permission for `GET /search`. — [Permissions source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens_rest.md)
- **Fine-grained permissions:** use **Work Item** Read, Create and Update for the project issue operations below (Create also covers posting notes on issues **and merge requests**, and Read covers reading both; the list puts both under Work Item, while MR `/discussions` is under Merge Request. So a token with only Merge Request permissions should use `/discussions`, not `/notes`). Use **Merge Request** Read (including diffs), Create and Update for MRs. `GET /search` needs **Global Search: Use**. — [Permissions source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/auth/tokens/fine_grained_access_tokens_rest.md)
- **Owners can block tokens:** group owners can disable personal tokens for the group's enterprise users, including existing ones. — [PAT source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/profile/personal_access_tokens.md)
- **List and get issues:** `GET /projects/:id/issues` with `search`, `state` and `scope` (default `all`), and `GET /projects/:id/issues/:issue_iid`. `GET /issues` defaults to `created_by_me`. With a GitLab.com feature flag on, its `scope=all` returns 400, so use project or group endpoints. — [Issues source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/issues.md)
- **Create or close an issue:** `POST /projects/:id/issues` with `title` and `description`. `PUT /projects/:id/issues/:issue_iid` with `state_event=close` or `reopen`. Unknown names in `add_labels` create new labels. — [Issues source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/issues.md)
- **Merge requests (MRs):** `GET /projects/:id/merge_requests[/:merge_request_iid]`. `POST` to the list needs `source_branch`, `target_branch` and `title`. `PUT` to one takes `state_event`. Sending an old `lock_version` when changing the title or description returns 409. — [Merge requests source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/merge_requests.md)
- **Diffs:** use `GET .../merge_requests/:merge_request_iid/diffs` with `page`, `per_page` and `unidiff`. Diffs can be `collapsed`. — [Merge requests source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/merge_requests.md). `/changes` is deprecated, with removal planned for REST API v5 and no date given. `merge_status` is also listed as deprecated. — [Deprecations source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/deprecations.md)
- **Comments:** `GET` or `POST /projects/:id/issues/:issue_iid/notes` or `/projects/:id/merge_requests/:merge_request_iid/notes`. The issue note body can have up to 1,000,000 characters. MR notes support `activity_filter=only_comments`. Issue notes use `internal`, not the deprecated `confidential`. — [Notes source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/notes.md). Threads use `/discussions`. — [Discussions source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/discussions.md)
- **Pagination:** `page` and `per_page` (default 20, maximum 100). Follow `Link: rel="next"`, especially for keyset pagination. Offset pagination has a maximum offset. URL-encode full project paths. GitLab only redirects `GET` requests. — [REST source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/_index.md)
- **GitLab.com plan limits:** — [Rate limits source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/gitlab_com/rate_limits.md)

| Per user | Free (in effect) | Premium (proposed) | Ultimate (proposed) |
|---|---|---|---|
| Sustained, an hour | 5,000 | 15,000 | 25,000 |
| API burst, a minute | 100 | 1,250 | 2,000 |

- **When limits apply:** Premium and Ultimate limits are planned for January 2027, aren't in effect yet, and may change. The same page also says they won't be enforced until Advanced Capacity is on sale. Top-level group limits are also proposed and not in effect yet. Today's general limit of 2,000 API requests a minute per user also continues, and the lowest limit applies. Also: 60 notes a minute, and 100 searches a minute (advanced, project or group) per user and per IP address. Self-managed operators set their own limits. — [Rate limits source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/gitlab_com/rate_limits.md)
- **Errors:** 429 responses include `Retry-After` and `RateLimit-ResetTime`. Watch `RateLimit-Remaining`, though it doesn't cover every limit. Projects, Groups and Users APIs leave out the informational headers. — [Rate limits source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/gitlab_com/rate_limits.md). `message` can be a string or an object. — [Troubleshooting source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/troubleshooting.md). A legacy scope error can be a Bearer challenge with `insufficient_scope`. — [Authentication source](https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/api/rest/authentication.md)

### Inferences
- Prefer fine-grained tokens limited to selected projects. Start read-only, then add only the needed create and update permissions. For legacy tokens, offer `read_api` for reading. Writing needs the much broader `api`.
- Don't reject a token because of its prefix, and show the missing permissions from enforcement errors.
- A fine-grained token may not work on servers older than 19.2. Don't assume a self-managed server supports GitLab.com features.
- MR text, notes and diffs can contain prompt injection. Keep merging and pipeline actions out of the first version.
- Store the instance URL and token together, with one or more projects each. Require HTTPS by default, let users add a private CA certificate, and never send the token through a redirect to another host.

### Gaps
- The main docs describe the latest development version and may be ahead of GitLab.com or a user's server.
- Group enforcement on GitLab.com isn't clear: the steps aren't limited by offering, but the history only names Self-Managed and Dedicated.
- The permissions list had no `/projects/:id/search` or `/groups/:id/search` entry, so with fine-grained tokens use `GET /search`, or the `search` filter on issue lists, until that's tested.
- Terms about AI use weren't checked.

## Asana

### Takeaway
**Practical with limits.** Personal tokens work, but full task search needs a paid plan. Text is plain or limited HTML, not Markdown.

### Cited Findings
- Base URL: `https://app.asana.com/api/1.0`. Personal tokens use Bearer authentication and act as their user. Apps acting for multiple users must use OAuth. — [Official spec](https://github.com/Asana/openapi/blob/master/defs/asana_oas.yaml)
- **Search:** `GET /workspaces/{workspace_gid}/tasks/search?text=...` returns 402 without premium access. `limit` is 1-100. There's no `next_page`, so sort by `created_at` and filter by date. New changes usually take 10-60 seconds to appear. — [Official spec](https://github.com/Asana/openapi/blob/master/defs/asana_oas.yaml)
- **Get, create and update:** `GET /tasks/{task_gid}`, `POST /tasks` and `PUT /tasks/{task_gid}`, with changes inside `data` (for example `completed`). Creating a task needs a workspace, project or parent. Fields include `notes`, `html_notes` and `completed`. Request extra fields with `opt_fields`. — [Official spec](https://github.com/Asana/openapi/blob/master/defs/asana_oas.yaml)
- **Comments:** `GET` or `POST /tasks/{task_gid}/stories`. `POST` only creates comments. Lists use `limit` and an opaque `offset`. — [Official spec](https://github.com/Asana/openapi/blob/master/defs/asana_oas.yaml)
- **OAuth scopes listed:** `tasks:read`, `tasks:write`, `stories:read`, `stories:write`. — [Official spec](https://github.com/Asana/openapi/blob/master/defs/asana_oas.yaml)
- **Limits (search excerpt):** 150 requests a minute on free domains, 1,500 on paid, and 60 for search. Keep to 50 GETs and 15 writes at once. 429 includes `Retry-After`. — [Rate limits](https://developers.asana.com/docs/rate-limits)

### Inferences
- Personal tokens probably can't be limited by scope, so enforce read-only and project limits locally. Store a token and workspace ID. One token may reach several workspaces. On free plans, list project tasks instead of searching. Comments can contain prompt injection.

### Gaps
- The documentation site refused access. Token creation steps, expiry, admin rules, deprecations, terms and service account plan rules are unverified.

## ClickUp

### Takeaway
**Practical with limits.** The official docs describe personal tokens as being for individual or testing use. All the API details below come from search excerpts.

### Cited Findings (all search excerpts)
- Personal tokens start with `pk_` and don't expire. Header: `Authorization: {personal_token}`, with no `Bearer` (OAuth uses Bearer). — [Authentication](https://developer.clickup.com/docs/authentication)
- **List or filter:** `GET https://api.clickup.com/api/v2/team/{team_Id}/task`. `team_Id` is the Workspace ID. Pages start at 0 and hold up to 100 tasks. Closed tasks and subtasks are left out by default. `include_markdown_description=true` returns Markdown. — [Filtered tasks](https://developer.clickup.com/reference/getfilteredteamtasks)
- **Comment:** `POST /api/v2/task/{task_id}/comment` with `comment_text` and `notify_all`. — [Create comment](https://developer.clickup.com/reference/createtaskcomment)
- **Limits per token, a minute:** Free, Unlimited and Business 100, Business Plus 1,000, Enterprise and Enterprise Plus 10,000. 429 responses include `X-RateLimit-Limit`, `-Remaining` and `-Reset`. — [Rate limits](https://developer.clickup.com/docs/rate-limits)

### Inferences
- This is filtered listing, not confirmed text search. Treat the token as having the user's full access and limit it locally. Store a Workspace ID per connection. Set `notify_all` to false by default, confirm posts, and treat text as untrusted.

### Gaps
- The documentation site refused access. Exact get, create and status-update requests, v3, error bodies, token settings page, admin rules, scopes and terms are unverified. Don't implement those operations from these notes alone.

## monday.com

### Takeaway
**Practical with limits, but hold off building on personal tokens.** They work today, but official pages conflict on whether API version 2027-04 and later will accept them.

### Cited Findings (all search excerpts)
- **Token:** it's sent as the raw `Authorization` value, isn't limited by scope, and can do what its user can. Regenerating it breaks apps using the old one. — [Authentication](https://api.developer.monday.com/docs/authentication)
- **Version:** send `API-Version: 2026-10`. One listing has 2026-07 in Maintenance, 2026-10 Current and 2027-01 as Release candidate. The same page's schedule says 2026-10 became Current on 26 October 2026 and moves to Maintenance on 15 January 2027, which doesn't fully agree. — [Versioning](https://developer.monday.com/api-reference/docs/api-versioning)
- **Version header:** one search summary said calls without it still work for now but will later return 400 `API_VERSION_REQUIRED`. The changelog title says it's now required. — [Changelog](https://developer.monday.com/api-reference/changelog/the-api-version-header-is-now-required)
- **2027-04 conflict:** one search summary said this version accepts only OAuth 2.1 tokens, and another specified that legacy OAuth 2.0 tokens return 401 `OAUTH21_TOKEN_REQUIRED`. — [OAuth 2.0 (legacy)](https://developer.monday.com/apps/docs/oauth-2-0). The migration guide says personal tokens can't be migrated. — [Migration](https://developer.monday.com/apps/docs/migrating-to-the-new-oauth-flow). The main authentication page still describes personal tokens. — [Authentication](https://developer.monday.com/api-reference/docs/authentication). 2027-04 is planned to become current on 1 April 2027, and may change. — [Release notes](https://developer.monday.com/api-reference/docs/release-notes)
- **Change status:** `change_simple_column_value(board_id: ID!, item_id: ID, column_id: String!, value: String, create_labels_if_missing)`. For a status column, `value` is its label or index. — [Columns](https://developer.monday.com/api-reference/reference/columns); [Status](https://developer.monday.com/api-reference/reference/status)
- **Other operations:** monday.com's MCP tools use `items_page` (with a cursor) and `create_update` for comments. — [MCP tools](https://developer.monday.com/api-reference/docs/platform-mcp-tools). The Python SDK's `create_item` takes `board_id`, `group_id`, `item_name` and `column_values`. GraphQL details weren't confirmed. — [Python SDK](https://developer.monday.com/api-reference/docs/python-sdk)
- **Limits and errors:** 10 million complexity points a minute, or 1 million on trial, NGO and free accounts. There's also a daily limit (`DAILY_LIMIT_EXCEEDED`) and 5,000 requests per 10 seconds per IP address. Wait for `retry_in_seconds`. — [Rate limits](https://developer.monday.com/api-reference/docs/rate-limits). Application errors can return HTTP 200 with `errors[]`. — [Errors](https://developer.monday.com/api-reference/docs/error-handling)

### Inferences
- If it's built now, pin 2026-10 and get written confirmation of the personal-token plan. Use a low-access user, allow only chosen boards, and keep one connection per account. Treat updates as untrusted.

### Gaps
- The documentation site refused access. The exact endpoint, GraphQL arguments for `items_page` and `create_update`, response fields, text format, token settings page, admin rules and API terms are unverified.

## Trello

### Takeaway
**Practical.** It needs an API key and a user token. Trello can show the token in the browser, so no callback is needed.

### Cited Findings
- **Create:** a key belongs to a Power-Up, which is managed at https://trello.com/apps/admin. Open `https://trello.com/1/authorize?expiration=30days&scope=read&response_type=token&key=KEY` with no `return_url`, and Trello shows the token. Scopes are `read`, `write` and `account`. Expiry is `1hour`, `1day`, `30days` or `never`. The key may be public, but the token must stay secret. — [Authorization](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/)
- **Request format:** base URL `https://api.trello.com/1`. — [Official spec](https://developer.atlassian.com/cloud/trello/swagger.v3.json). Header: `Authorization: OAuth oauth_consumer_key="KEY", oauth_token="TOKEN"`. — [Authorization](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/)
- **Changes:** OAuth 2.0 with granular scopes became available on 15 September 2026, and existing apps can move when ready. The changelog portion checked gave no end date for key and token access. — [Changelog](https://developer.atlassian.com/cloud/trello/changelog/)
- **Read:** `GET /search?query=...` (with `idBoards`, `modelTypes`, `cards_page`), `GET /cards/{id}`, and `GET /cards/{id}/actions?filter=commentCard` (`page` 0-19). — [Official spec](https://developer.atlassian.com/cloud/trello/swagger.v3.json)
- **Write:** `POST /cards` with `idList` (required), `name` and `desc`. `POST /cards/{id}/actions/comments` with `text`. `PUT /cards/{id}` with `idList` to move a card, or `closed` to change its closed state. Find lists with `GET /boards/{id}/lists`. These values are query parameters. — [Official spec](https://developer.atlassian.com/cloud/trello/swagger.v3.json)
- **Limits:** 300 requests per 10 seconds per key, 100 per 10 seconds per token, and 100 per 900 seconds for `/1/members/`. 429 errors include `API_TOKEN_LIMIT_EXCEEDED` and `API_KEY_LIMIT_EXCEEDED`. — [Rate limits](https://developer.atlassian.com/cloud/trello/guides/rest-api/rate-limits/)

### Inferences
- Use `read` and `30days` by default. Use the header so secrets stay out of URLs. `read` still covers all of the user's boards, so limit boards locally. One connection per account can cover many boards. Comments can contain prompt injection.

### Gaps
- Who can create a Power-Up, plan and admin rules, text format and AI terms weren't checked.

## Discord

### Takeaway
**Practical with limits.** Use a bot token. Someone who manages the server must add the bot, and reading message text needs the Message Content intent. Don't ask for a personal account token.

### Cited Findings
- **Request format:** use `https://discord.com/api/v10`. Without a version, requests use deprecated v6. Send `Authorization: Bot TOKEN` and `User-Agent: DiscordBot ($url, $versionNumber)`. Bot tokens are on the app's Bot page. — [API reference](https://docs.discord.com/developers/reference)
- **Message Content intent:** without it, most message text is empty. Apps with fewer than 10,000 users can turn it on in the Developer Portal, and larger ones need review. — [Gateway](https://docs.discord.com/developers/events/gateway)
- **Search:** `GET /guilds/{guild.id}/messages/search?content=...` needs `READ_MESSAGE_HISTORY`, and Message Content affects access. `limit` is 1-25 and `offset` up to 9,975. While indexing, it returns **202** with code `110000` and `retry_after`. — [Messages](https://docs.discord.com/developers/resources/message)
- **Read:** `GET /channels/{channel.id}/messages`, with `limit` 1-100 (default 50) and one of `before`, `after` or `around`. It needs `VIEW_CHANNEL`. Without `READ_MESSAGE_HISTORY`, the list is empty. — [Messages](https://docs.discord.com/developers/resources/message)
- **Post or reply:** `POST /channels/{channel.id}/messages` with `content` (up to 2,000 characters), `message_reference` for replies and `allowed_mentions`. It needs `SEND_MESSAGES`. — [Messages](https://docs.discord.com/developers/resources/message)
- **Limits:** 50 requests a second overall, plus limits per route. 429 includes `Retry-After`. 10,000 responses with 401, 403 or 429 in 10 minutes temporarily block an IP address. — [Rate limits](https://docs.discord.com/developers/topics/rate-limits)
- **AI (search excerpt):** message content can't be used to train AI models, including LLMs, without Discord's permission. — [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy)

### Inferences
- Use one user-owned bot across chosen servers and channels, without administrator permission. Set `allowed_mentions: {"parse": []}` by default (confirm this in the reference). Messages can contain prompt injection.

### Gaps
- The exact server permission for adding a bot, token lifetime, the rule on automating personal accounts and full Developer Terms weren't verified.

## Microsoft Teams

### Takeaway
**Not practical with a pasted long-lived token** for reading and writing. Use local Microsoft sign-in instead. A Workflows webhook URL can be pasted, but it can only post.

### Cited Findings
- **Local sign-in:** Microsoft's authorization code flow supports desktop apps and PKCE. Its example uses a localhost redirect. — [Auth code flow](https://github.com/MicrosoftDocs/entra-docs/blob/main/docs/identity-platform/v2-oauth2-auth-code-flow.md). Device code flow is `POST https://login.microsoftonline.com/{tenant}/oauth2/v2.0/devicecode`, then polling `/token`. The example access token lasts 3,599 seconds. — [Device code](https://github.com/MicrosoftDocs/entra-docs/blob/main/docs/identity-platform/v2-oauth2-device-code.md). Microsoft calls device code high-risk and recommends blocking it wherever possible. — [Authentication flows](https://github.com/MicrosoftDocs/entra-docs/blob/main/docs/identity/conditional-access/concept-authentication-flows.md)
- **Read:** `GET https://graph.microsoft.com/v1.0/teams/{team-id}/channels/{channel-id}/messages?$top=20`. `$top` defaults to 20 (maximum 50). Use `$expand=replies`, and follow `@odata.nextLink`. — [List messages](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/api/channel-list-messages.md). Least delegated permission: `ChannelMessage.Read.All`. Resource-specific app access is `ChannelMessage.Read.Group`. — [Permissions](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/includes/permissions/channel-list-messages-permissions.md)
- **Post:** `POST /teams/{team-id}/channels/{channel-id}/messages`. — [Channel](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/api/channel-post-messages.md) (`ChannelMessage.Send`, [permissions](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/includes/permissions/channel-post-messages-permissions.md)). Chats use `POST /chats/{chat-id}/messages`. — [Chat](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/api/chat-post-messages.md) (`ChatMessage.Send`, [permissions](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/includes/permissions/chat-post-messages-permissions.md)). These posting permissions are for users. The only app permission, `Teamwork.Migrate.All`, is for migration.
- **Account limits:** these endpoints don't support personal Microsoft accounts. — [Permissions](https://github.com/microsoftgraph/microsoft-graph-docs-contrib/blob/main/api-reference/v1.0/includes/permissions/channel-post-messages-permissions.md)
- **Webhooks:** Office 365 Connectors, including connector-based incoming webhooks, were retired in May 2026. Workflows webhooks accept Adaptive Cards and MessageCards. They belong to specific users and can be orphaned when an owner leaves. — [Deprecation note](https://github.com/MicrosoftDocs/msteams-docs/blob/main/msteams-platform/includes/deprecation-note.md)

### Inferences
- Tenant policy may block sign-in. Treat a webhook URL as a secret for one destination. Keep one connection per tenant, and treat messages as untrusted.

### Gaps
- Search request rules, admin consent per permission, throttling numbers, error bodies, refresh-token lifetime, Workflows licensing and Microsoft API terms weren't checked.

## Google Drive and Docs

### Takeaway
**Not practical with a simple pasted token.** A local OAuth sign-in works without a hosted callback, using the user's own Google Cloud client. A service account key can work for files shared with it, but it's a sensitive long-lived secret.

### Cited Findings
- Desktop apps can use a `http://127.0.0.1:port` redirect. Google says to always use PKCE. — [Native apps](https://developers.google.com/identity/protocols/oauth2/native-app)
- For external apps in Testing, refresh tokens expire after **7 days**, except for basic profile scopes. They can also stop working after six months without use. Each account is limited to 100 per client. — [OAuth](https://developers.google.com/identity/protocols/oauth2)
- Device sign-in supports Drive's `drive.file` and `drive.appdata`, but no Gmail or Calendar scopes. — [Device flow](https://developers.google.com/identity/protocols/oauth2/limited-input-device)
- `drive.file` is non-sensitive and covers files the app creates or the user opens or selects. `drive.readonly` and `drive` are restricted. — [Drive scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- **Drive v3 endpoints:** the base URL is `https://www.googleapis.com/drive/v3/`. Use `GET files?q=...&pageSize=...&pageToken=...`, `GET files/{fileId}`, `GET files/{fileId}/export?mimeType=...`, and `GET` or `POST files/{fileId}/comments`. — [Drive discovery](https://www.googleapis.com/discovery/v1/apis/drive/v3/rest)
- **Docs v1 endpoints:** use `GET https://docs.googleapis.com/v1/documents/{documentId}` and `POST .../{documentId}:batchUpdate`. — [Docs discovery](https://docs.googleapis.com/$discovery/rest?version=v1)
- Service accounts use signed JWTs, not a Bearer key sent directly. — [OAuth](https://developers.google.com/identity/protocols/oauth2)
- **Drive limits:** quotas use units per minute, per project and per user. Over the limit, Drive returns 403 or sometimes 429. — [Drive limits](https://developers.google.com/workspace/drive/api/guides/limits)
- **AI policy:** Google Workspace user data can't be used to create, train or improve AI models, except that user's personalised model for an appropriate use. Scraping and permanent copies are also prohibited. — [Workspace policy](https://developers.google.com/workspace/workspace-api-user-data-developer-policy)

### Inferences
- Start with `drive.file` and chosen files. It won't search the user's whole Drive. Keep one connection per Google account. Document text can contain prompt injection.

### Gaps
- OAuth verification rules for user-owned projects, service account key restrictions, sharing rules, export formats and size limits weren't checked. The policy's effect on sending data to outside LLMs (without training) needs its own review.

## Gmail and Google Calendar

### Takeaway
**Not practical with a simple pasted token.** Use the same local Google sign-in as Drive. Calendar is the safer place to start. Reading Gmail needs a restricted scope and exposes very sensitive, untrusted text.

### Cited Findings
- `gmail.readonly`, `gmail.compose` and `gmail.modify` are restricted. `gmail.send` is sensitive. — [Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes)
- **Gmail v1 endpoints:** the base URL is `https://gmail.googleapis.com/`. Use `GET gmail/v1/users/{userId}/messages?q=...&maxResults=...&pageToken=...`, then `GET .../messages/{id}?format=...`. Create drafts with `POST .../drafts`. The discovery document also lists narrower draft and message scopes, whose status wasn't checked. — [Gmail discovery](https://gmail.googleapis.com/$discovery/rest?version=v1) ([copy read](https://www.googleapis.com/discovery/v1/apis/gmail/v1/rest))
- **Gmail limits:** the quota page listed 1,200,000 units a minute per project and 6,000 per user per project. Cost depends on the method. Over the quota, it returns 403 or 429. — [Gmail quota](https://developers.google.com/workspace/gmail/api/reference/quota)
- **Calendar v3 endpoints:** the base URL is `https://www.googleapis.com/calendar/v3/`. Use `GET calendars/{calendarId}/events` with `q`, `timeMin`, `timeMax`, `maxResults`, `pageToken` or `syncToken`. Create events with `POST` to the same path. — [Calendar discovery](https://www.googleapis.com/discovery/v1/apis/calendar/v3/rest)
- **Calendar scopes and limits:** `calendar.events.readonly` reads events and `calendar.events` edits them. — [Calendar scopes](https://developers.google.com/workspace/calendar/api/auth). Limits use a sliding one-minute window, and errors are 403 or 429. — [Calendar quota](https://developers.google.com/workspace/calendar/api/guides/quota)
- The 7-day Testing expiry also applies to these scopes. Changing the password can also invalidate refresh tokens with Gmail scopes. — [OAuth](https://developers.google.com/identity/protocols/oauth2). The AI rules in the Drive section also apply. — [Workspace policy](https://developers.google.com/workspace/workspace-api-user-data-developer-policy)

### Inferences
- Create drafts instead of sending, and don't let an email trigger actions on its own. Keep one connection per account, with separate read-only and write access.

### Gaps
- MIME formats, batch limits, Calendar numbers, which parameters work with `syncToken`, narrower Gmail scopes, Gmail app passwords (IMAP) and Workspace admin rules weren't checked.

## Airtable

### Takeaway
**Practical.** Personal tokens can be limited by both scope and base.

### Cited Findings
- **Token:** create one at https://airtable.com/create/tokens, then choose scopes and bases or workspaces. It's shown once, acts as its creator, and works until it's regenerated or deleted. — [PAT guide](https://airtable.com/developers/web/guides/personal-access-tokens). Header: `Authorization: Bearer TOKEN`. Tokens are for yourself, a client or your company. Integrations where other users grant access should use OAuth. — [Authentication](https://airtable.com/developers/web/api/authentication)
- **Scopes:** `data.records:read`, `data.records:write`, `data.recordComments:read`, `data.recordComments:write` and `schema.bases:read`. — [Scopes](https://airtable.com/developers/web/api/scopes)
- **Search:** `GET https://api.airtable.com/v0/{baseId}/{tableIdOrName}` with `filterByFormula`, `fields`, `pageSize` (maximum 100) and `offset`. It returns `records[]` with `id`, `createdTime` and `fields`. Empty fields are left out. An expired page sequence returns 422 `LIST_RECORDS_ITERATOR_NOT_AVAILABLE`, so start again. Use `POST .../listRecords` for long URLs. — [List records](https://airtable.com/developers/web/api/list-records)
- **Write:** create with `POST` to the same table URL. — [Create](https://airtable.com/developers/web/api/create-records). Update with `PATCH .../{recordId}` and `fields`. **`PUT` clears any fields that aren't sent.** `typecast` is off by default. — [Update](https://airtable.com/developers/web/api/update-record)
- **Comment:** `POST .../{recordId}/comments` with `text` and optional `parentCommentId`. `@[userId]` creates a mention. — [Create comment](https://airtable.com/developers/web/api/create-comment)
- **Limits:** 5 requests a second per base, and 50 a second across a user's personal tokens. After 429, wait 30 seconds. — [Rate limits](https://airtable.com/developers/web/api/rate-limits)

### Inferences
- Minimum read setup: record read on chosen bases, plus schema read to discover tables. One token can cover several bases, but separate tokens limit access better. Escape formula input and use only `PATCH`. Record text can contain prompt injection.

### Gaps
- Full error bodies, the list-comments path, admin restrictions beyond service accounts, monthly plan limits and AI terms weren't checked.

## Zendesk

### Takeaway
**Not practical with API tokens.** Existing accounts can't create new ones, accounts created on or after 28 July 2026 can't use them, and all stop working on 30 April 2027. OAuth without a hosted callback may be possible, but needs more work.

### Cited Findings
- **Shutdown dates:** from 28 July 2026, tokens unused for 30 days or more are deactivated. They're deleted after 60 days deactivated, and accounts created from that date can't use API tokens. From **27 October 2026**, no new tokens can be created. On **30 April 2027**, all remaining tokens stop working. — [Changelog](https://developer.zendesk.com/api-reference/changelog/changelog/)
- **OAuth client:** create one at Admin Center > Apps and integrations > APIs > OAuth clients. Public clients need the browser flow with PKCE. Client credentials need no redirect, but Zendesk says they're only for secure server environments, not mobile or other apps where the secret could be exposed. Actions appear under the client's creator. — [OAuth migration](https://developer.zendesk.com/documentation/authentication/oauth-migration/)
- **Browser-flow tokens:** for clients created from 30 April 2026, access tokens last 30 minutes by default (5 minutes to 48 hours). Refresh tokens last 30 days (7-90) and are replaced each time. Example scope: `tickets:read`. Migration examples use `https://{subdomain}.zendesk.com/oauth/tokens`. — [OAuth migration](https://developer.zendesk.com/documentation/authentication/oauth-migration/). The separate `/api/v2/oauth/tokens` creation endpoint was deprecated on 26 August 2026. — [Changelog](https://developer.zendesk.com/api-reference/changelog/changelog/)
- **Distribution:** API calls use `Authorization: Bearer {access_token}`. Integrations for multiple customers must use global OAuth tokens. Zendesk says its Developer Terms prohibit sharing API credentials with third parties. — [Security](https://developer.zendesk.com/api-reference/introduction/security-and-auth/)
- **Search and read:** `GET /api/v2/search?query=...` returns up to 1,000 results, 100 per page. — [Search](https://developer.zendesk.com/api-reference/ticketing/ticket-management/search/). `GET /api/v2/tickets/{ticket_id}`. — [Tickets](https://developer.zendesk.com/api-reference/ticketing/tickets/tickets/). `GET /api/v2/tickets/{ticket_id}/comments`. — [Comments](https://developer.zendesk.com/api-reference/ticketing/tickets/ticket_comments/)
- **Write:** `POST /api/v2/tickets` creates a ticket and `PUT /api/v2/tickets/{ticket_id}` updates one, including `status`. — [Tickets](https://developer.zendesk.com/api-reference/ticketing/tickets/tickets/). In the comment object, use `body` or `html_body`. `public: false` makes an internal note. — [Comments](https://developer.zendesk.com/api-reference/ticketing/tickets/ticket_comments/)
- **Support API limits, requests a minute:** Team 200, Growth and Professional 400, Enterprise 700, Enterprise Plus 2,500. Each user can update a ticket 30 times in 10 minutes. 429 includes `Retry-After`. — [Rate limits](https://developer.zendesk.com/api-reference/introduction/rate-limits/)

### Inferences
- A public PKCE client with a localhost redirect would suit a desktop app, but localhost support wasn't confirmed. Always set `public: false` unless the user approves a public reply. Keep one connection per subdomain. Tickets can contain prompt injection and personal data.

### Gaps
- Localhost redirect support, client-credentials token lifetime, full request bodies, scopes for each endpoint, and AI terms weren't checked.

## Intercom

### Takeaway
**Practical for your own workspace, with limits.** A pasted access token works, but replies can reach customers. Start with read-only tools.

### Cited Findings
- **Token (search excerpt):** create an app in the Developer Hub to get a token for your own workspace. Access to other people's data needs OAuth. — [Developer FAQs](https://www.intercom.com/help/en/articles/9071694-intercom-developer-faqs)
- **Request format:** Bearer authentication, with US, EU and Australian base URLs: `https://api.intercom.io`, `https://api.eu.intercom.io` and `https://api.au.intercom.io`. `Intercom-Version` defaults to the app's version. — [2.14 spec](https://github.com/intercom/Intercom-OpenAPI/blob/main/descriptions/2.14/api.intercom.io.yaml)
- **Version:** 2.18 is the highest numbered version in the official spec repository. The unnumbered `0` version there is separate. — [Versions](https://github.com/intercom/Intercom-OpenAPI/tree/main/descriptions)
- **Conversations:** `POST /conversations/search`, `GET /conversations/{conversation_id}`, `POST .../reply`, and `POST .../parts` to manage a conversation. `display_as=plaintext` returns plain text when retrieving one. — [2.18 spec](https://github.com/intercom/Intercom-OpenAPI/blob/main/descriptions/2.18/api.intercom.io.yaml)
- **Tickets:** `POST /tickets/search`, `POST /tickets`, `PUT /tickets/{ticket_id}` and `POST /tickets/{ticket_id}/reply`. — [2.18 spec](https://github.com/intercom/Intercom-OpenAPI/blob/main/descriptions/2.18/api.intercom.io.yaml)
- **Limits (search excerpt):** 10,000 calls a minute per workspace, shared by private apps, and 25,000 across all apps. They're spread over 10-second windows. Over the limit, it returns 429 `rate_limit_exceeded`. Older pages say 1,000. — [Rate limiting](https://developers.intercom.com/docs/references/rest-api/errors/rate-limiting)

### Inferences
- Send `Intercom-Version: 2.18` after testing the account. Keep one connection per workspace and region. Confirm every reply, use internal notes where possible, and treat conversations as untrusted personal data.

### Gaps
- The documentation site didn't respond to direct requests. Exact permissions, token lifetime, plan and admin rules, version support dates, full request bodies, search pagination and AI terms are unverified.

## HubSpot

### Takeaway
**Practical with limits.** Use a service key, not a legacy private app. It needs an admin or developer permission, and its beta status is unclear.

### Cited Findings
- **Service key:** Development > Keys > Service keys. It needs super admin or Developer tools access. Choose object scopes, such as `crm.objects.contacts.read`. Scopes can be edited and keys rotated. Service keys can't be used for webhooks. There's a combined limit of 100 project-based apps, service keys and MCP connectors per account. — [Service keys](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys)
- **Beta status is unclear:** they entered public beta on 10 February 2026. — [Changelog](https://developers.hubspot.com/changelog/service-keys). The September changelog says "now available" and recommends them, including for AI agent integrations. — [September changelog](https://developers.hubspot.com/changelog/legacy-apis-and-legacy-apps-whats-going-unsupported-and-when). No explicit general availability announcement was found.
- **Shutdown dates:** legacy private apps can't be created from 28 September 2026 (new accounts) or 26 October 2026 (existing accounts). Existing ones must migrate by September 2027. v1-v3 APIs become unsupported in September 2027, and v4 on 30 March 2027. — [Changelog](https://developers.hubspot.com/changelog/legacy-apis-and-legacy-apps-whats-going-unsupported-and-when)
- **Request format:** base URL `https://api.hubapi.com`, with `Authorization: Bearer KEY`. The version is in the path, such as `/crm/objects/2026-09/contacts`. — [Service keys](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys)
- **Search:** `POST /crm/objects/2026-09/{object}/search`. The default is 10 results a page, with a maximum of 200 a page and 10,000 in total. It's limited to 5 requests a second per account. — [Search](https://developers.hubspot.com/docs/api-reference/latest/crm/search-the-crm)
- **Tickets:** `GET` or `PATCH /crm/objects/2026-09/tickets/{ticketId}`, and `POST /crm/objects/2026-09/tickets`. — [Tickets](https://developers.hubspot.com/docs/api-reference/latest/crm/objects/tickets/guide)
- **Notes:** `POST /crm/objects/2026-09/notes`, with text in `hs_note_body` (up to 65,536 characters). — [Notes](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/guide)
- **Limits:** Free and Starter get 100 requests per 10 seconds per app and 250,000 a day per account. Professional gets 190 and 625,000, and Enterprise 190 and 1,000,000. 429 errors include `policyName`. — [Usage limits](https://developers.hubspot.com/docs/developer-tooling/platform/usage-guidelines). Service keys have the same limits as privately distributed apps. — [Service keys](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys)

### Inferences
- Start with read scopes for only the needed objects. Pin `2026-09`. Keep one key per HubSpot account. CRM text can contain prompt injection and personal data.

### Gaps
- Key lifetime without rotation, exact ticket and note scopes, note associations, regional URLs, search pagination and AI terms weren't checked.
