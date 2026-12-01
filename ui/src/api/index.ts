import { request } from './client'
import type {
  Chat,
  ChatRequest,
  ChatSummary,
  GitHubConfig,
  LLMConfig,
  ModelList,
  Page,
  Repository,
  Run,
  RunLog,
  SandboxConfig,
  Task,
  TaskRequest,
  UserConfig,
} from './types'

export { checkHealth } from './client'
export * from './types'

export const createTask = (task: TaskRequest) =>
  request<{ id: string }>('/tasks', { method: 'POST', body: JSON.stringify(task) })

export const getConfig = () => request<UserConfig>('/config')

export const updateLLMConfig = (config: LLMConfig & { api_key?: string }) =>
  request<void>('/config/llm', { method: 'PUT', body: JSON.stringify(config) })

export const updateGitHubConfig = (config: GitHubConfig & { app_private_key?: string }) =>
  request<void>('/config/github', { method: 'PUT', body: JSON.stringify(config) })

export const updateSandboxConfig = (config: SandboxConfig) =>
  request<void>('/config/sandbox', { method: 'PUT', body: JSON.stringify(config) })

export const listModels = () => request<ModelList>('/models')

export const listRepos = () => request<Repository[]>('/repos')

export const listTasks = (limit: number, offset: number) =>
  request<Page<Task>>(`/tasks?limit=${limit}&offset=${offset}`)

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

export const listChats = (limit: number, offset: number) =>
  request<Page<ChatSummary>>(`/chats?limit=${limit}&offset=${offset}`)

export const getChat = (id: string) => request<Chat>(chatPath(id))

export const sendMessage = (id: string, message: string) =>
  request<void>(`${chatPath(id)}/messages`, { method: 'POST', body: JSON.stringify({ message }) })

export const deleteChat = (id: string) => request<void>(chatPath(id), { method: 'DELETE' })
