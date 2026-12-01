import { request } from './client'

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

export const listIntegrations = () => request<Integration[]>('/integrations')

export const updateIntegration = (id: string, status: IntegrationStatus) =>
  request<void>(`/integrations/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: JSON.stringify({ status }),
  })
