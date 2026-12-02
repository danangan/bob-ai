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
  | { section: 'task'; view: 'edit'; id: string }
  | { section: 'skills' }
  | {
      section: 'settings'
      page: SettingsPage
      /** For the variables page. */
      target: VariableTarget | null
      /** For the integrations page, or null for all of them. */
      integrationId: string | null
    }

const PATHS: Record<Section, string> = { chat: '#/chats', task: '#/tasks' }

export const skillsHref = '#/skills'
const settingsHref = '#/settings'
export const settingsPageHref = (page: SettingsPage) =>
  page === 'general' ? settingsHref : `${settingsHref}/${page}`
export const integrationHref = (id: string) =>
  `${settingsPageHref('integrations')}/${encodeURIComponent(id)}`
/** Opens the form with its name and type already filled in. */
export const variableHref = ({ name, secret }: VariableTarget) =>
  `${settingsPageHref('variables')}?${new URLSearchParams({ name, secret: String(secret) })}`
export const historyHref = (section: Section) => PATHS[section]
export const newHref = (section: Section) => `${PATHS[section]}/new`
export const detailHref = (section: Section, id: string) =>
  `${PATHS[section]}/${encodeURIComponent(id)}`
export const editTaskHref = (id: string) => `${detailHref('task', id)}/edit`

function parse(hash: string): Route {
  if (hash === skillsHref) return { section: 'skills' }
  const settings = hash.match(/^#\/settings(?:\/(variables|integrations))?(?:\/([^/?]+))?(?:\?(.*))?$/)
  if (settings) {
    const page = (settings[1] ?? 'general') as SettingsPage
    const query = new URLSearchParams(settings[3])
    const name = query.get('name')
    const target = name ? { name, secret: query.get('secret') === 'true' } : null
    const integrationId =
      page === 'integrations' && settings[2] ? decodeURIComponent(settings[2]) : null
    return { section: 'settings', page, target, integrationId }
  }
  const match = hash.match(/^#\/(chats|tasks)(?:\/(.+))?$/)
  if (!match) return { section: 'task', view: 'new' }
  const section = match[1] === 'chats' ? 'chat' : 'task'
  if (!match[2]) return { section, view: 'history' }
  if (match[2] === 'new') return { section, view: 'new' }
  const edit = section === 'task' && match[2].match(/^(.+)\/edit$/)
  if (edit) return { section, view: 'edit', id: decodeURIComponent(edit[1]) }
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
