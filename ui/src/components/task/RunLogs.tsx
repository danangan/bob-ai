import { useCallback, useRef } from 'react'
import { getRunLogs, type RunLog } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { RunLogEntry } from './RunLogEntry'

const POLL_MS = 3000

interface Props {
  id: string
  active: boolean
}

/** Use the run ID as the key, so another run's logs aren't kept. */
export function RunLogs({ id, active }: Props) {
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
  const { data: logs, error } = usePolling(fetcher, active ? POLL_MS : null)

  return (
    <>
      {error && (
        <ErrorAlert>Could not load logs: {error}</ErrorAlert>
      )}
      {!logs && !error && <Skeleton className="h-24" />}
      {logs?.length === 0 && (
        <p className="text-muted-foreground text-sm">{active ? 'No logs yet' : 'This run has no logs'}</p>
      )}
      {logs && logs.length > 0 && (
        <ol className="bg-muted min-w-0 divide-y rounded-md px-3">
          {logs.map((log) => (
            <RunLogEntry key={log.seq} log={log} />
          ))}
        </ol>
      )}
    </>
  )
}
