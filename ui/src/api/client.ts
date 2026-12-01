import { invoke } from '@tauri-apps/api/core'
import { fetch } from '@tauri-apps/plugin-http'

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

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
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
