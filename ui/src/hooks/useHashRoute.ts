import { useEffect, useState } from 'react'

export type Section = 'chat' | 'task'

export type Route =
  | { section: Section; view: 'new' | 'history' }
  | { section: Section; view: 'detail'; id: string }
  | { section: 'settings' }

const PATHS: Record<Section, string> = { chat: '#/chats', task: '#/tasks' }

export const settingsHref = '#/settings'
export const historyHref = (section: Section) => PATHS[section]
export const newHref = (section: Section) => `${PATHS[section]}/new`
export const detailHref = (section: Section, id: string) =>
  `${PATHS[section]}/${encodeURIComponent(id)}`

function parse(hash: string): Route {
  if (hash === settingsHref) return { section: 'settings' }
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
