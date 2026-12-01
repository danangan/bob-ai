import { getCurrentWindow } from '@tauri-apps/api/window'

export type Theme = 'system' | 'light' | 'dark'

const STORAGE_KEY = 'theme'

const systemDark = window.matchMedia('(prefers-color-scheme: dark)')
const listeners = new Set<() => void>()

function load(): Theme {
  const saved = localStorage.getItem(STORAGE_KEY)
  return saved === 'light' || saved === 'dark' ? saved : 'system'
}

let theme = load()

function applyToPage() {
  const dark = theme === 'dark' || (theme === 'system' && systemDark.matches)
  const { classList } = document.documentElement
  classList.add('changing-theme')
  classList.toggle('dark', dark)
  // Applies the new colors before transitions are turned on again
  void getComputedStyle(document.body).color
  requestAnimationFrame(() => classList.remove('changing-theme'))
}

/** For the title bar. On macOS, this also changes what the page sees as the system's
 * theme, until it's reset with null. */
async function applyToWindow() {
  try {
    await getCurrentWindow().setTheme(theme === 'system' ? null : theme)
  } catch (e) {
    console.error('Could not set the window theme', e)
  }
}

/** Call before rendering, so the page doesn't start with the wrong theme. */
export function startTheme() {
  applyToPage()
  applyToWindow()
  systemDark.addEventListener('change', applyToPage)
}

export const getTheme = () => theme

export function setTheme(value: Theme) {
  theme = value
  localStorage.setItem(STORAGE_KEY, value)
  applyToPage()
  applyToWindow()
  listeners.forEach((listener) => listener())
}

export function subscribeToTheme(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}
