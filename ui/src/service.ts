import { invoke } from '@tauri-apps/api/core'

export interface ServiceStatus {
  /** The backend's version must be the same. */
  version: string
  on: boolean
  running: boolean
  changing: boolean
  /** Why the last change failed. */
  error: string | null
}

/** Returns null if the backend runs with the app, such as in development. */
export const getServiceStatus = () => invoke<ServiceStatus | null>('service_status')

export const startService = () => invoke<void>('start_service')

export const restartService = () => invoke<void>('restart_service')

export const stopService = () => invoke<void>('stop_service')
