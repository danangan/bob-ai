import { memo, useCallback, useRef } from 'react'
import { getRunLogs, type RunLog } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { cn } from '@/lib/utils'

const POLL_MS = 3000

const LABELS: Record<RunLog['type'], string> = {
  system: 'System prompt',
  human: 'Task',
  ai: 'Agent',
  tool: 'Tool result',
  summary: 'Summary of earlier messages',
  error: 'Error',
  cancelled: 'Cancelled',
}

function Text({ children, className }: { children: string; className?: string }) {
  return (
    <pre className={cn('bg-background max-h-96 overflow-auto rounded-md p-3 text-xs break-words whitespace-pre-wrap', className)}>
      {children}
    </pre>
  )
}

/** Memoized, since polling re-renders the list. */
const LogEntry = memo(function LogEntry({ log }: { log: RunLog }) {
  const failed = log.type === 'error' || log.failed
  const calls = log.tool_calls ?? []
  const names = log.name ?? calls.map((call) => call.name ?? 'unknown tool').join(', ')
  return (
    <li className="py-3">
      <details open={log.type === 'ai' || log.type === 'error'}>
        <summary className={cn('cursor-pointer text-sm break-words', failed && 'text-destructive')}>
          <span className="font-medium">{LABELS[log.type]}</span>
          {names && <span className="font-mono text-xs"> · {names}</span>}
          <span className="text-muted-foreground text-xs">
            {' · '}
            {new Date(log.created_at).toLocaleTimeString()}
            {log.input_tokens !== undefined && ` · ${log.input_tokens} in / ${log.output_tokens} out tokens`}
          </span>
        </summary>
        <div className="mt-2 grid gap-2">
          {log.reasoning && <Text className="text-muted-foreground italic">{log.reasoning}</Text>}
          {log.content && <Text className={cn(failed && 'bg-destructive/10 text-destructive')}>{log.content}</Text>}
          {calls.map((call, i) => (
            <Text key={i} className={cn('font-mono', call.error && 'bg-destructive/10 text-destructive')}>
              {[
                call.name ?? 'unknown tool',
                typeof call.args === 'string' ? call.args : JSON.stringify(call.args, null, 2),
                call.error,
              ]
                .filter(Boolean)
                .join('\n')}
            </Text>
          ))}
          {!log.reasoning && !log.content && calls.length === 0 && (
            <p className="text-muted-foreground text-xs">Empty</p>
          )}
        </div>
      </details>
    </li>
  )
})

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
        <Alert variant="destructive">
          <AlertDescription>Could not load logs: {error}</AlertDescription>
        </Alert>
      )}
      {!logs && !error && <Skeleton className="h-24" />}
      {logs?.length === 0 && (
        <p className="text-muted-foreground text-sm">{active ? 'No logs yet' : 'This run has no logs'}</p>
      )}
      {logs && logs.length > 0 && (
        <ol className="bg-muted min-w-0 divide-y rounded-md px-3">
          {logs.map((log) => (
            <LogEntry key={log.seq} log={log} />
          ))}
        </ol>
      )}
    </>
  )
}
