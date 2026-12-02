import { request } from './client'

export interface ModelList {
  /** null when the LLM server can't be used */
  default: string | null
  models: string[]
  error: string | null
  problem: 'not_configured' | 'unreachable' | null
}

export interface Repository {
  full_name: string
  default_branch: string
}

// The API never returns the saved API key or private key
export interface LLMConfig {
  api_url: string
}

export type GitHubAuthType = 'app' | 'token'

// The API never returns the saved private key or API token
export interface GitHubConfig {
  auth_type: GitHubAuthType
  app_client_id: string | null
}

export interface GitHubConfigUpdate {
  auth_type: GitHubAuthType
  app_client_id?: string
  app_private_key?: string
  api_token?: string
}

export interface SandboxConfig {
  enabled: boolean
}

export interface UserConfig {
  llm: LLMConfig | null
  github: GitHubConfig | null
  sandbox: SandboxConfig
}

export const getConfig = () => request<UserConfig>('/config')

export const updateLLMConfig = (config: LLMConfig & { api_key?: string }) =>
  request<void>('/config/llm', { method: 'PUT', body: JSON.stringify(config) })

export const updateGitHubConfig = (config: GitHubConfigUpdate) =>
  request<void>('/config/github', { method: 'PUT', body: JSON.stringify(config) })

export const updateSandboxConfig = (config: SandboxConfig) =>
  request<void>('/config/sandbox', { method: 'PUT', body: JSON.stringify(config) })

export const listModels = () => request<ModelList>('/models')

export const listRepos = () => request<Repository[]>('/repos')
