import { useCallback, type ReactNode } from 'react'
import { deleteTask, getTask, isActive } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { CancelTaskButton } from './CancelTaskButton'
import { DeleteButton } from '@/components/DeleteButton'
import { RetryTaskButton } from './RetryTaskButton'
import { RunList } from './RunList'
import { TaskInfo } from './TaskInfo'
import { StatusBadge } from '@/components/StatusBadge'

const POLL_MS = 3000

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="grid min-w-0 gap-2">
      <h3 className="text-muted-foreground text-xs font-medium tracking-wide uppercase">{title}</h3>
      {children}
    </section>
  )
}

interface Props {
  id: string
  onChanged: () => void
  onDeleted: () => void
}

export function TaskDetail({ id, onChanged, onDeleted }: Props) {
  const fetcher = useCallback(() => getTask(id), [id])
  const { data, error, refresh } = usePolling(fetcher, POLL_MS)
  const task = data?.id === id ? data : null

  if (!task) {
    return error ? (
      <ErrorAlert className="max-w-3xl">{error}</ErrorAlert>
    ) : (
      <Skeleton className="h-96 max-w-3xl" />
    )
  }

  async function handleChanged() {
    onChanged()
    await refresh()
  }

  return (
    <Card className="max-w-3xl">
      <CardHeader>
        <div className="flex items-center gap-3">
          <CardTitle>{task.repo}</CardTitle>
          <StatusBadge status={task.status} />
          <div className="ml-auto flex gap-2">
            {(task.status === 'pending' || task.status === 'running') && (
              <CancelTaskButton
                key={`cancel-${task.id}`}
                id={task.id}
                scheduled={task.schedule !== null}
                onCancelled={handleChanged}
              />
            )}
            <DeleteButton
              key={task.id}
              title="Delete this task?"
              description="This can't be undone. It also deletes the task's schedule, runs and logs. Any branch or pull request it created stays on GitHub."
              disabledReason={
                task.status === 'running' || task.status === 'cancelling'
                  ? "A running task can't be deleted"
                  : undefined
              }
              onDelete={() => deleteTask(task.id)}
              onDeleted={onDeleted}
            />
          </div>
        </div>
        <TaskInfo task={task} />
      </CardHeader>
      <Separator />
      <CardContent className="grid gap-6">
        <Section title="Instruction">
          <pre className="bg-muted rounded-md p-3 text-sm break-words whitespace-pre-wrap">
            {task.instruction}
          </pre>
        </Section>
        {(task.status === 'failed' || task.status === 'cancelled') && (
          <RetryTaskButton key={`retry-${task.id}`} id={task.id} onRetried={handleChanged} />
        )}
        <Section title="Runs">
          <RunList key={task.id} taskId={task.id} polling={isActive(task.status) || task.schedule !== null} />
        </Section>
        {error && (
          <ErrorAlert>Refresh failed: {error}</ErrorAlert>
        )}
      </CardContent>
    </Card>
  )
}
