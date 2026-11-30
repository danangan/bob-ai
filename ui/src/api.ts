export type TaskStatus = 'pending' | 'running' | 'success' | 'failed'

export interface Task {
  id: string
  instruction: string
  repo: string
  base_branch: string
  model: string | null
  status: TaskStatus
  result: string | null
  created_at: string
  updated_at: string
}

export interface TaskRequest {
  instruction: string
  repo: string
  base_branch: string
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

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const detail = Array.isArray(body?.detail)
      ? body.detail.map((d: { msg: string }) => d.msg).join(', ')
      : body?.detail
    throw new Error(detail ?? `${res.status} ${res.statusText}`)
  }
  return res.status === 204 ? (undefined as T) : res.json()
}

export const createTask = (task: TaskRequest) =>
  request<{ id: string }>('/tasks', { method: 'POST', body: JSON.stringify(task) })

export const listModels = () => request<ModelList>('/models')

export const listRepos = () => request<Repository[]>('/repos')

export const listTasks = () => request<Task[]>('/tasks')

export const getTask = (id: string) => request<Task>(`/tasks/${encodeURIComponent(id)}`)

export const deleteTask = (id: string) =>
  request<void>(`/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' })

export const isActive = (status: TaskStatus) => status === 'pending' || status === 'running'
