import { Pencil } from 'lucide-react'
import { useCallback, useEffect, type ReactNode } from 'react'
import { deleteTask, getTask, isActive, listModels, type Task } from '@/api'
import { DeleteButton } from '@/components/common/DeleteButton'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { editTaskHref } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'
import { describeCron } from '@/lib/schedule'
import { taskTitle } from '@/lib/utils'
import { CancelTaskButton } from './CancelTaskButton'
import { RetryTaskButton } from './RetryTaskButton'
import { RunList } from './RunList'
import { StatusBadge } from './StatusBadge'

const POLL_MS = 3000

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid min-w-0 content-start gap-1">
      <h2 className="text-muted-foreground text-sm">{label}</h2>
      <div className="text-sm break-words">{children}</div>
    </div>
  )
}

function ModelName({ task }: { task: Task }) {
  const { data: models } = usePolling(listModels, null)
  if (task.model) return <span className="font-mono">{task.model}</span>
  return <span className="font-mono">{models ? `${models.default} (default)` : 'Default'}</span>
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
  const status = task?.status

  // Otherwise, the sidebar shows the old one until its next refresh
  useEffect(() => {
    if (status) onChanged()
  }, [status, onChanged])

  if (!task) {
    return (
      <PageLayout>
        {error ? <ErrorAlert>{error}</ErrorAlert> : <Skeleton className="h-96" />}
      </PageLayout>
    )
  }

  async function handleChanged() {
    onChanged()
    await refresh()
  }

  const finished = task.status === 'failed' || task.status === 'cancelled' || task.status === 'success'

  return (
    <PageLayout>
      <section className="grid min-w-0 gap-5" aria-label="Details">
        <div className="grid min-w-0 gap-1">
          <p className="text-muted-foreground font-mono text-xs break-all">Task ID {task.id}</p>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="min-w-0 text-xl font-medium break-words">{taskTitle(task)}</h1>
            <StatusBadge status={task.status} />
          </div>
        </div>
        <pre className="bg-muted rounded-2xl p-4 font-sans text-sm break-words whitespace-pre-wrap">
          {task.instruction}
        </pre>
        <div className="grid gap-4 sm:grid-cols-2">
          {task.repos.length > 0 && (
            <Field label="Repositories">
              <ul className="grid gap-0.5 font-mono">
                {task.repos.map((repo) => (
                  <li key={repo} className="break-all">
                    {repo}
                  </li>
                ))}
              </ul>
              {task.base_branch && (
                <p className="text-muted-foreground mt-1">
                  Base branch: <span className="font-mono">{task.base_branch}</span>
                </p>
              )}
            </Field>
          )}
          <Field label="Model">
            <ModelName task={task} />
          </Field>
          {task.schedule && (
            <Field label="Schedule">
              {describeCron(task.schedule)} ({task.timezone})
            </Field>
          )}
          {task.next_run_at && (
            <Field label="Next run">{new Date(task.next_run_at).toLocaleString()}</Field>
          )}
        </div>
        {task.system_prompt && (
          <details>
            <summary className="text-muted-foreground cursor-pointer text-sm">System prompt</summary>
            <pre className="bg-muted mt-2 rounded-2xl p-4 font-sans text-sm break-words whitespace-pre-wrap">
              {task.system_prompt}
            </pre>
          </details>
        )}
        <p className="text-muted-foreground text-xs">
          Created {new Date(task.created_at).toLocaleString()} · Updated{' '}
          {new Date(task.updated_at).toLocaleString()}
        </p>
        <div className="flex flex-wrap items-start gap-2">
          <Button asChild variant="outline" size="sm">
            <a href={editTaskHref(task.id)}>
              <Pencil /> Edit
            </a>
          </Button>
          {finished && (
            <RetryTaskButton
              key={`retry-${task.id}`}
              id={task.id}
              label={task.status === 'success' ? 'Run again' : 'Retry'}
              pendingLabel={task.status === 'success' ? 'Starting…' : 'Retrying…'}
              onRetried={handleChanged}
            />
          )}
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
        {error && <ErrorAlert>Refresh failed: {error}</ErrorAlert>}
      </section>
      <section className="grid min-w-0 gap-2 border-t pt-6">
        <h2 className="text-base font-medium">Runs</h2>
        <RunList key={task.id} taskId={task.id} polling={isActive(task.status) || task.schedule !== null} />
      </section>
    </PageLayout>
  )
}
