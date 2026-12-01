import { useEffect, useState } from 'react'

export type Section = 'chat' | 'task'

export type SettingsPage = 'general' | 'variables' | 'integrations'

/** A variable or secret to add or replace. */
export interface VariableTarget {
  name: string
  secret: boolean
}

export type Route =
  | { section: Section; view: 'new' | 'history' }
  | { section: Section; view: 'detail'; id: string }
  | { section: 'skills' }
  | { section: 'settings'; page: SettingsPage; target: VariableTarget | null }

const PATHS: Record<Section, string> = { chat: '#/chats', task: '#/tasks' }

export const skillsHref = '#/skills'
export const settingsHref = '#/settings'
export const settingsPageHref = (page: SettingsPage) =>
  page === 'general' ? settingsHref : `${settingsHref}/${page}`
/** Opens the form with its name and type already filled in. */
export const variableHref = ({ name, secret }: VariableTarget) =>
  `${settingsPageHref('variables')}?${new URLSearchParams({ name, secret: String(secret) })}`
export const historyHref = (section: Section) => PATHS[section]
export const newHref = (section: Section) => `${PATHS[section]}/new`
export const detailHref = (section: Section, id: string) =>
  `${PATHS[section]}/${encodeURIComponent(id)}`

function parse(hash: string): Route {
  if (hash === skillsHref) return { section: 'skills' }
  const settings = hash.match(/^#\/settings(?:\/(variables|integrations))?(?:\?(.*))?$/)
  if (settings) {
    const page = (settings[1] ?? 'general') as SettingsPage
    const query = new URLSearchParams(settings[2])
    const name = query.get('name')
    const target = name ? { name, secret: query.get('secret') === 'true' } : null
    return { section: 'settings', page, target }
  }
  const match = hash.match(/^#\/(chats|tasks)(?:\/(.+))?$/)
  if (!match) return { section: 'task', view: 'new' }
  const section = match[1] === 'chats' ? 'chat' : 'task'
  if (!match[2]) return { section, view: 'history' }
  if (match[2] === 'new') return { section, view: 'new' }
  return { section, view: 'detail', id: decodeURIComponent(match[2]) }
}

export function useHashRoute() {
  const [route, setRoute] = useState(() => parse(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parse(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
