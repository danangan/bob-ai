import type { SettingsPage } from '@/hooks/useHashRoute'

/** In the menu's order. */
export const SETTINGS_LABELS: Record<SettingsPage, string> = {
  general: 'General',
  integrations: 'Integrations',
  variables: 'Secrets and variables',
}

export const SETTINGS_PAGES = Object.keys(SETTINGS_LABELS) as SettingsPage[]
