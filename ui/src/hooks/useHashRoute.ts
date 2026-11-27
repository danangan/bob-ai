import { useEffect, useState } from 'react'

export type Route = { page: 'new' } | { page: 'task'; id: string }

function parse(hash: string): Route {
  const match = hash.match(/^#\/tasks\/(.+)$/)
  return match ? { page: 'task', id: decodeURIComponent(match[1]) } : { page: 'new' }
}

export const taskHref = (id: string) => `#/tasks/${encodeURIComponent(id)}`

export function useHashRoute() {
  const [route, setRoute] = useState(() => parse(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parse(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
