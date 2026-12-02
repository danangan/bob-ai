import { request } from './client'
import { type Filters, type Page, bulkDelete, pageQuery } from './shared'

export type ReplyStatus = 'pending' | 'running' | 'cancelling' | 'success' | 'failed' | 'cancelled'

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
  repos: string[]
  model: string
  created_at: string
  messages: ChatMessage[]
}

export interface ChatRequest {
  message: string
  repo?: string
  repos?: string[]
  base_branch?: string
  model?: string
}

const chatPath = (id: string) => `/chats/${encodeURIComponent(id)}`

export const createChat = (chat: ChatRequest) =>
  request<{ id: string }>('/chats', { method: 'POST', body: JSON.stringify(chat) })

/** Filters: search and has_repo. */
export const listChats = (limit: number, offset: number, filters: Filters = {}) =>
  request<Page<ChatSummary>>(`/chats?${pageQuery(limit, offset, filters)}`)

export const getChat = (id: string) => request<Chat>(chatPath(id))

export const updateChatModel = (id: string, model: string) =>
  request<Chat>(`${chatPath(id)}/model?model=${encodeURIComponent(model)}`, { method: 'PATCH' })

export const renameChat = (id: string, title: string) =>
  request<Chat>(`${chatPath(id)}/title`, { method: 'PATCH', body: JSON.stringify({ title }) })

export const sendMessage =(id: string, message: string) =>
  request<void>(`${chatPath(id)}/messages`, { method: 'POST', body: JSON.stringify({ message }) })

export const cancelChat = (id: string) =>
  request<void>(`${chatPath(id)}/cancel`, { method: 'POST' })

export const deleteChat = (id: string) => request<void>(chatPath(id), { method: 'DELETE' })

export const deleteChats = (ids: string[]) => bulkDelete('/chats', ids)
