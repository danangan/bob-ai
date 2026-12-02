import { useState } from 'react'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useRunLogs } from '@/hooks/useRunLogs'
import { RunLogEntry } from './RunLogEntry'

interface Props {
  id: string
  active: boolean
}

/** Use the run ID as the key, so another run's logs aren't kept. */
export function RunLogs({ id, active }: Props) {
  // `count` changes each time, which also resets ones the user opened or closed
  const [all, setAll] = useState<{ expanded?: boolean; count: number }>({ count: 0 })
  const setExpanded = (expanded: boolean) => setAll(({ count }) => ({ expanded, count: count + 1 }))
  const { data: logs, error } = useRunLogs(id, active)

  // P1.7: pair each tool result with its call. Results that have a matching call are
  // shown under it, not as a separate row. Failures stay visible.
  const results: Record<string, NonNullable<typeof logs>[number]> = {}
  const paired = new Set<number>()
  const callIds = new Set<string>()
  for (const log of logs ?? []) {
    for (const call of log.tool_calls ?? []) if (call.id) callIds.add(call.id)
  }
  for (const log of logs ?? []) {
    if (log.type === 'tool' && log.tool_call_id && callIds.has(log.tool_call_id)) {
      results[log.tool_call_id] = log
      paired.add(log.seq)
    }
  }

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
        <>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => setExpanded(true)}>
              Expand all
            </Button>
            <Button variant="outline" size="sm" onClick={() => setExpanded(false)}>
              Collapse all
            </Button>
          </div>
          <ol className="bg-muted min-w-0 divide-y rounded-xl px-4">
            {logs.filter((log) => !paired.has(log.seq)).map((log) => (
              <RunLogEntry key={`${log.seq}:${all.count}`} log={log} expanded={all.expanded} results={results} />
            ))}
          </ol>
        </>
      )}
    </>
  )
}
