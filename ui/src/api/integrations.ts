import { request } from './client'

export type IntegrationStatus = 'enabled' | 'disabled'

export interface InstanceSettings {
  name: string
  status: IntegrationStatus
  /** The name of the secret each secret field uses. */
  secrets: Record<string, string>
  /** Non-sensitive values stored directly on the instance. */
  static: Record<string, string>
}

export interface Instance extends InstanceSettings {
  id: string
  /** What its tools' names start with. */
  tool_prefix: string
  /** Why the agent can't use it, if it can't. */
  problems: string[]
}

export interface IntegrationField {
  key: string
  label: string
  description: string
  /** Whether it can only use a secret. */
  secret: boolean
  required: boolean
  default: string | null
}

export interface IntegrationTool {
  name: string
  description: string
  makes_changes: boolean
}

/** A template. The agent uses its instances. */
export interface Integration {
  id: string
  name: string
  category: string
  summary: string
  /** Markdown. */
  description: string
  fields: IntegrationField[]
  tools: IntegrationTool[]
  instances: Instance[]
}

export const listIntegrations = () => request<Integration[]>('/integrations')

export const createInstance = (integrationId: string, settings: InstanceSettings) =>
  request<{ id: string }>(`/integrations/${encodeURIComponent(integrationId)}/instances`, {
    method: 'POST',
    body: JSON.stringify(settings),
  })

export const updateInstance = (id: string, settings: InstanceSettings) =>
  request<void>(`/integration-instances/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: JSON.stringify(settings),
  })

export const deleteInstance = (id: string) =>
  request<void>(`/integration-instances/${encodeURIComponent(id)}`, { method: 'DELETE' })
