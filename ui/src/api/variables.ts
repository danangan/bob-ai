import { request } from './client'

export interface Variable {
  name: string
  /** null for a secret, which the API never returns. */
  value: string | null
  secret: boolean
  updated_at: string
}

export const listVariables = () => request<Variable[]>('/variables')

export const saveVariable = (name: string, variable: { value: string; secret: boolean }) =>
  request<void>(`/variables/${encodeURIComponent(name)}`, {
    method: 'PUT',
    body: JSON.stringify(variable),
  })

export const deleteVariable = (name: string) =>
  request<void>(`/variables/${encodeURIComponent(name)}`, { method: 'DELETE' })
