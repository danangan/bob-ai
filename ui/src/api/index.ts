import { request } from './client'
import type {
  Chat,
  ChatRequest,
  ChatSummary,
  Filters,
  GitHubConfig,
  LLMConfig,
  ModelList,
  Page,
  Plugin,
  PluginStatus,
  Repository,
  Run,
  RunLog,
  SandboxConfig,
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

export const listPlugins = () => request<Plugin[]>('/plugins')

export const updatePlugin = (id: string, status: PluginStatus) =>
  request<void>(`/plugins/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: JSON.stringify({ status }),
  })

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
