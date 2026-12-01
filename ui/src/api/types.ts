export type RunStatus = 'running' | 'success' | 'failed' | 'cancelling' | 'cancelled'

/** The latest run's status, unless the task is waiting for a run or was cancelled
 * before its first one. */
export type TaskStatus = RunStatus | 'scheduled' | 'pending'

export type ReplyStatus = 'pending' | 'running' | 'success' | 'failed'

export interface Task {
  id: string
  title: string | null
  instruction: string
  /** null for the default, which is to open a pull request. */
  system_prompt: string | null
  repo: string | null
  base_branch: string | null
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

export interface BulkDeleteResult {
  /** The ones that are running. */
  kept: string[]
}

/** Query parameters. Empty ones are left out. */
export type Filters = Record<string, string>

export interface TaskRequest {
  title?: string
  instruction: string
  /** Replaces the default. The repo is only optional with one. */
  system_prompt?: string
  repo?: string
  base_branch?: string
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

export interface Variable {
  name: string
  /** null for a secret, which the API never returns. */
  value: string | null
  secret: boolean
  updated_at: string
}

export type IntegrationStatus = 'enabled' | 'disabled'

export interface Integration {
  id: string
  name: string
  /** Markdown. */
  description: string
  status: IntegrationStatus
  variables: {
    name: string
    description: string
    secret: boolean
    /** Why the integration can't use it, if it can't. */
    problem: string | null
  }[]
  tools: { name: string; description: string }[]
}

/** A skill that hasn't been saved. */
export interface SkillDraft {
  name: string
  description: string
  /** Markdown. */
  content: string
  /** The file or URL it's from. */
  source: string
}

export interface Skill extends SkillDraft {
  enabled: boolean
  updated_at: string
}

export interface SourceFile {
  path: string
  content: string
}

export interface ExtractionResult {
  skills: SkillDraft[]
  /** Files that couldn't be used, and why. */
  problems: string[]
}

export const isActive = (status: TaskStatus | ReplyStatus) =>
  status === 'pending' || status === 'running' || status === 'cancelling'
