import { useCallback, useEffect, useRef, useState } from 'react'
import { errorMessage } from '@/lib/errors'

/** `fetcher` must not change on each render. Responses from a previous one are ignored. */
export function usePolling<T>(fetcher: () => Promise<T>, intervalMs: number | null) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const fetcherRef = useRef(fetcher)
  fetcherRef.current = fetcher

  const refresh = useCallback(async () => {
    const fetcher = fetcherRef.current
    try {
      const data = await fetcher()
      if (fetcher !== fetcherRef.current) return
      setData(data)
      setError(null)
    } catch (e) {
      if (fetcher !== fetcherRef.current) return
      setError(errorMessage(e))
    }
  }, [])

  useEffect(() => {
    refresh()
    if (intervalMs === null) return
    const id = setInterval(refresh, intervalMs)
    return () => clearInterval(id)
  }, [refresh, intervalMs])

  return { data, error, refresh }
}
