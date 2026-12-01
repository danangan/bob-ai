import { useCallback } from 'react'
import { isActive, listRuns } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePages } from '@/hooks/usePages'
import { Pagination } from './Pagination'
import { RunItem } from './RunItem'

const POLL_MS = 3000

interface Props {
  taskId: string
  /** Whether the runs can change. */
  polling: boolean
}

/** Newest first. Use the task ID as the key, so another task's page isn't kept. */
export function RunList({ taskId, polling }: Props) {
  const fetchPage = useCallback(
    (limit: number, offset: number) => listRuns(taskId, limit, offset),
    [taskId],
  )
  const { items: runs, error, page, pages, setPage } = usePages(fetchPage, polling ? POLL_MS : null)

  return (
    <>
      {error && (
        <Alert variant="destructive">
          <AlertDescription>Could not load runs: {error}</AlertDescription>
        </Alert>
      )}
      {!runs && !error && <Skeleton className="h-24" />}
      {runs?.length === 0 && <p className="text-muted-foreground text-sm">No runs yet</p>}
      {runs && runs.length > 0 && (
        <ol className="grid min-w-0 gap-3">
          {runs.map((run, i) => (
            <RunItem
              key={run.id}
              run={run}
              active={isActive(run.status)}
              showResult={page === 0 && i === 0}
            />
          ))}
        </ol>
      )}
      <Pagination label="Runs pages" page={page} pages={pages} onChange={setPage} />
    </>
  )
}
