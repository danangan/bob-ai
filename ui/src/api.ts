import { invoke } from '@tauri-apps/api/core'
import { fetch } from '@tauri-apps/plugin-http'

export type RunStatus = 'running' | 'success' | 'failed' | 'cancelling' | 'cancelled'

/** The latest run's status, unless the task is waiting for a run or was cancelled
 * before its first one. */
export type TaskStatus = RunStatus | 'scheduled' | 'pending'

export type ReplyStatus = 'pending' | 'running' | 'success' | 'failed'

export interface Task {
  id: string
  instruction: string
  repo: string
  base_branch: string
  model: string | null
  status: TaskStatus
  /** Cron, or null for a one-time task. */
  schedule: string | null
  timezone: string | null
  next_run_at: string | null
  created_at: string
  updated_at: string
}

export interface Run {
  id: string
  status: RunStatus
  result: string | null
  started_at: string
  finished_at: string | null
}

export interface Page<T> {
  items: T[]
  total: number
}

export interface TaskRequest {
  instruction: string
  repo: string
  base_branch: string
  model?: string
  schedule?: string
  timezone?: string
}

export interface RunLog {
  seq: number
  type: 'system' | 'human' | 'ai' | 'tool' | 'summary' | 'error' | 'cancelled'
  content: string
  created_at: string
  // Only for 'ai'
  reasoning?: string
  // args is text if it couldn't be parsed
  tool_calls?: { name: string | null; args: Record<string, unknown> | string | null; error?: string | null }[]
  input_tokens?: number
  output_tokens?: number
  // Only for 'tool'
  name?: string | null
  failed?: boolean
}

export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  status: ReplyStatus
  steps: string[]
  created_at: string
}

export interface ChatSummary {
  id: string
  title: string
  repo: string | null
  updated_at: string
}

export interface Chat extends ChatSummary {
  base_branch: string | null
  model: string
  created_at: string
  messages: ChatMessage[]
}

export interface ChatRequest {
  message: string
  repo?: string
  base_branch?: string
  model?: string
}

export interface ModelList {
  default: string
  models: string[]
  error: string | null
}

export interface Repository {
  full_name: string
  default_branch: string
}

// The API never returns the saved API key or private key
export interface LLMConfig {
  api_url: string
}

export interface GitHubConfig {
  app_client_id: string
}

export interface SandboxConfig {
  enabled: boolean
}

export interface UserConfig {
  llm: LLMConfig | null
  github: GitHubConfig | null
  sandbox: SandboxConfig
}

// Must match src-tauri/src/background.rs, src-tauri/src/backend.rs and
// src-tauri/capabilities/default.json
const API_URL = 'http://127.0.0.1:8000'

let cachedToken: string | null = null

async function getToken() {
  cachedToken ??= await invoke<string>('api_token')
  return cachedToken
}

const send = (path: string, token: string, init?: RequestInit) =>
  fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...init?.headers,
    },
  })

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = await getToken()
  let res = await send(path, token, init)
  if (res.status === 401) {
    // The backend creates a new one if the file is deleted
    if (cachedToken === token) cachedToken = null
    const newToken = await getToken()
    if (newToken !== token) res = await send(path, newToken, init)
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const detail = Array.isArray(body?.detail)
      ? body.detail.map((d: { msg: string }) => d.msg).join(', ')
      : body?.detail
    throw new Error(detail ?? `${res.status} ${res.statusText}`)
  }
  return res.status === 204 ? (undefined as T) : res.json()
}

/** Doesn't send the token. The version is null if the backend isn't packaged. */
export async function checkHealth(): Promise<{ version: string | null }> {
  const res = await fetch(`${API_URL}/healthz`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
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

export const isActive = (status: TaskStatus | ReplyStatus) =>
  status === 'pending' || status === 'running' || status === 'cancelling'
