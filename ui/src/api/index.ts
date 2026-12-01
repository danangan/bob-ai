import { request } from './client'
import type {
  BulkDeleteResult,
  Chat,
  ChatRequest,
  ChatSummary,
  ExtractionResult,
  Filters,
  GitHubConfig,
  LLMConfig,
  ModelList,
  Page,
  Integration,
  IntegrationStatus,
  Repository,
  Run,
  RunLog,
  SandboxConfig,
  Skill,
  SkillDraft,
  SourceFile,
  Task,
  TaskRequest,
  UserConfig,
  Variable,
} from './types'

export { checkHealth } from './client'
export * from './types'

function pageQuery(limit: number, offset: number, filters: Filters) {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  for (const [name, value] of Object.entries(filters)) {
    if (value) query.set(name, value)
  }
  return query
}

/** The most IDs the API accepts at once, and the largest page it returns. */
const MAX_BATCH = 100

async function bulkDelete(path: string, ids: string[]): Promise<BulkDeleteResult> {
  const kept: string[] = []
  for (let i = 0; i < ids.length; i += MAX_BATCH) {
    const result = await request<BulkDeleteResult>(`${path}/bulk-delete`, {
      method: 'POST',
      body: JSON.stringify({ ids: ids.slice(i, i + MAX_BATCH) }),
    })
    kept.push(...result.kept)
  }
  return { kept }
}

export const deleteTasks = (ids: string[]) => bulkDelete('/tasks', ids)

export const deleteChats = (ids: string[]) => bulkDelete('/chats', ids)

/** Gets the IDs from every page. */
export async function listAllIds(
  fetchPage: (limit: number, offset: number) => Promise<Page<{ id: string }>>,
): Promise<string[]> {
  const ids = new Set<string>()
  let total = 0
  let offset = 0
  do {
    const page = await fetchPage(MAX_BATCH, offset)
    page.items.forEach((item) => ids.add(item.id))
    total = page.total
    offset += MAX_BATCH
  } while (offset < total)
  return [...ids]
}

export const createTask = (task: TaskRequest) =>
  request<{ id: string }>('/tasks', { method: 'POST', body: JSON.stringify(task) })

export const getConfig = () => request<UserConfig>('/config')

export const updateLLMConfig = (config: LLMConfig & { api_key?: string }) =>
  request<void>('/config/llm', { method: 'PUT', body: JSON.stringify(config) })

export const updateGitHubConfig = (config: GitHubConfig & { app_private_key?: string }) =>
  request<void>('/config/github', { method: 'PUT', body: JSON.stringify(config) })

export const updateSandboxConfig = (config: SandboxConfig) =>
  request<void>('/config/sandbox', { method: 'PUT', body: JSON.stringify(config) })

export const listVariables = () => request<Variable[]>('/variables')

export const saveVariable = (name: string, variable: { value: string; secret: boolean }) =>
  request<void>(`/variables/${encodeURIComponent(name)}`, {
    method: 'PUT',
    body: JSON.stringify(variable),
  })

export const deleteVariable = (name: string) =>
  request<void>(`/variables/${encodeURIComponent(name)}`, { method: 'DELETE' })

export const listIntegrations = () => request<Integration[]>('/integrations')

export const updateIntegration = (id: string, status: IntegrationStatus) =>
  request<void>(`/integrations/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: JSON.stringify({ status }),
  })

export const listSkills = () => request<Skill[]>('/skills')

/** These can take minutes, and don't save the skills. */
export const extractSkills = (files: SourceFile[]) =>
  request<ExtractionResult>('/skills/extract', { method: 'POST', body: JSON.stringify({ files }) })

export const extractGitHubSkills = (url: string) =>
  request<ExtractionResult>('/skills/extract-github', {
    method: 'POST',
    body: JSON.stringify({ url }),
  })

const skillPath = (name: string) => `/skills/${encodeURIComponent(name)}`

export const saveSkill = ({ name, ...skill }: SkillDraft) =>
  request<void>(skillPath(name), { method: 'PUT', body: JSON.stringify(skill) })

export const setSkillEnabled = (name: string, enabled: boolean) =>
  request<void>(`${skillPath(name)}/status`, { method: 'PUT', body: JSON.stringify({ enabled }) })

export const deleteSkill = (name: string) => request<void>(skillPath(name), { method: 'DELETE' })

export const listModels = () => request<ModelList>('/models')

export const listRepos = () => request<Repository[]>('/repos')

/** Filters: search, status and scheduled. */
export const listTasks = (limit: number, offset: number, filters: Filters = {}) =>
  request<Page<Task>>(`/tasks?${pageQuery(limit, offset, filters)}`)

export const getTask = (id: string) => request<Task>(`/tasks/${encodeURIComponent(id)}`)

export const listRuns = (taskId: string, limit: number, offset: number) =>
  request<Page<Run>>(`/tasks/${encodeURIComponent(taskId)}/runs?limit=${limit}&offset=${offset}`)

export const getRunLogs = (id: string, after: number) =>
  request<RunLog[]>(`/runs/${encodeURIComponent(id)}/logs?after=${after}`)

export const retryTask = (id: string) =>
  request<void>(`/tasks/${encodeURIComponent(id)}/retry`, { method: 'POST' })

export const cancelTask = (id: string) =>
  request<void>(`/tasks/${encodeURIComponent(id)}/cancel`, { method: 'POST' })

export const deleteTask = (id: string) =>
  request<void>(`/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' })

const chatPath = (id: string) => `/chats/${encodeURIComponent(id)}`

export const createChat = (chat: ChatRequest) =>
  request<{ id: string }>('/chats', { method: 'POST', body: JSON.stringify(chat) })

/** Filters: search and has_repo. */
export const listChats = (limit: number, offset: number, filters: Filters = {}) =>
  request<Page<ChatSummary>>(`/chats?${pageQuery(limit, offset, filters)}`)

export const getChat = (id: string) => request<Chat>(chatPath(id))

export const sendMessage = (id: string, message: string) =>
  request<void>(`${chatPath(id)}/messages`, { method: 'POST', body: JSON.stringify({ message }) })

export const deleteChat = (id: string) => request<void>(chatPath(id), { method: 'DELETE' })
