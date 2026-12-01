import { useCallback, useRef } from 'react'
import { getRunLogs, type RunLog } from '@/api'
import { usePolling } from './usePolling'

const POLL_MS = 3000

/** Use the run ID as the component's key, so another run's logs aren't kept. */
export function useRunLogs(id: string, active: boolean) {
  // Logs can be large, so each poll only gets the new ones
  const loaded = useRef<RunLog[]>([])
  const fetcher = useCallback(async () => {
    const lastSeq = () => loaded.current[loaded.current.length - 1]?.seq ?? 0
    const logs = await getRunLogs(id, lastSeq())
    // An overlapping poll may have already added some
    const added = logs.filter((log) => log.seq > lastSeq())
    if (added.length > 0) loaded.current = [...loaded.current, ...added]
    return loaded.current
  }, [id])
  return usePolling(fetcher, active ? POLL_MS : null)
}
