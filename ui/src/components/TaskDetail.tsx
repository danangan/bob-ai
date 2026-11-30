import { useCallback, type ReactNode } from 'react'
import { getTask, isActive } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { cn } from '@/lib/utils'
import { DeleteTaskButton } from './DeleteTaskButton'
import { Linkify } from './Linkify'
import { StatusBadge } from './StatusBadge'

const POLL_MS = 3000

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="grid gap-2">
      <h3 className="text-muted-foreground text-xs font-medium tracking-wide uppercase">{title}</h3>
      {children}
    </section>
  )
}

const preClass = 'bg-muted rounded-md p-3 text-sm whitespace-pre-wrap break-words'

interface Props {
  id: string
  onDeleted: () => void
}

export function TaskDetail({ id, onDeleted }: Props) {
  const fetcher = useCallback(() => getTask(id), [id])
  const { data, error } = usePolling(fetcher, POLL_MS)
  const task = data?.id === id ? data : null

  if (!task) {
    return error ? (
      <Alert variant="destructive" className="max-w-3xl">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    ) : (
      <Skeleton className="h-96 max-w-3xl" />
    )
  }

  const failed = task.status === 'failed'

  return (
    <Card className="max-w-3xl">
      <CardHeader>
        <div className="flex items-center gap-3">
          <CardTitle>{task.repo}</CardTitle>
          <StatusBadge status={task.status} />
          <DeleteTaskButton key={task.id} task={task} onDeleted={onDeleted} />
        </div>
        <dl className="mt-2 grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-muted-foreground">ID</dt>
          <dd className="font-mono">{task.id}</dd>
          <dt className="text-muted-foreground">Base branch</dt>
          <dd className="font-mono">{task.base_branch}</dd>
          {task.model && (
            <>
              <dt className="text-muted-foreground">Model</dt>
              <dd className="font-mono break-all">{task.model}</dd>
            </>
          )}
          <dt className="text-muted-foreground">Created</dt>
          <dd>{new Date(task.created_at).toLocaleString()}</dd>
          <dt className="text-muted-foreground">Updated</dt>
          <dd>{new Date(task.updated_at).toLocaleString()}</dd>
        </dl>
      </CardHeader>
      <Separator />
      <CardContent className="grid gap-6">
        <Section title="Instruction">
          <pre className={preClass}>{task.instruction}</pre>
        </Section>
        <Section title={failed ? 'Error' : 'Result'}>
          {isActive(task.status) ? (
            <p className="text-muted-foreground text-sm">
              Agent is {task.status === 'pending' ? 'queued' : 'working'}…
            </p>
          ) : (
            <pre className={cn(preClass, failed && 'bg-destructive/10 text-destructive')}>
              {task.result ? <Linkify text={task.result} /> : 'No output'}
            </pre>
          )}
        </Section>
        {error && (
          <Alert variant="destructive">
            <AlertDescription>Refresh failed: {error}</AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}
