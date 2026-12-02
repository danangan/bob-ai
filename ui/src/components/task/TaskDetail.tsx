import { useCallback, useEffect, type ReactNode } from 'react'
import { deleteTask, getTask, isActive, listModels, updateTaskModel } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { SidePanel } from '@/components/page/SidePanel'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { CancelTaskButton } from './CancelTaskButton'
import { DeleteButton } from '@/components/common/DeleteButton'
import { RetryTaskButton } from './RetryTaskButton'
import { RunList } from './RunList'
import { TaskInfo } from './TaskInfo'
import { ModelSelect } from '@/components/common/ModelSelect'
import { taskTitle } from '@/lib/utils'
import { StatusBadge } from '@/components/task/StatusBadge'

const POLL_MS = 3000

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="grid min-w-0 gap-2">
      <h2 className="text-muted-foreground text-sm">{title}</h2>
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
  const modelsFetcher = useCallback(() => listModels(), [])
  const { data: models, error: modelsError, refresh: refreshModels } = usePolling(modelsFetcher, POLL_MS)
  const status = task?.status

  // Otherwise, the sidebar shows the old one until its next refresh
  useEffect(() => {
    if (status) onChanged()
  }, [status, onChanged])

  if (!task) {
    return (
      <PageLayout title="Task">
        {error ? <ErrorAlert>{error}</ErrorAlert> : <Skeleton className="h-96" />}
      </PageLayout>
    )
  }

  async function handleChanged() {
    onChanged()
    await refresh()
  }

  const actions = (
    <>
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
    </>
  )

  return (
    <PageLayout
      title={
        <>
          <span className="break-words">{taskTitle(task)}</span>
          <StatusBadge status={task.status} />
        </>
      }
      subtitle={task.title && task.repo}
      actions={actions}
      panel={
        <SidePanel title="Details">
          <TaskInfo task={task} />
          <ModelSelect
            models={models ?? null}
            value={task.model ?? models?.default ?? ''}
            onChange={async (model) => {
              await updateTaskModel(task.id, model)
              await refresh()
            }}
            error={modelsError}
            onRetry={refreshModels}
          />
        </SidePanel>
      }
    >
      <Section title="Instruction">
        <pre className="bg-muted rounded-2xl p-4 font-sans text-sm break-words whitespace-pre-wrap">
          {task.instruction}
        </pre>
      </Section>
      {task.system_prompt && (
        <details>
          <summary className="text-muted-foreground cursor-pointer text-sm">System prompt</summary>
          <pre className="bg-muted mt-2 rounded-2xl p-4 font-sans text-sm break-words whitespace-pre-wrap">
            {task.system_prompt}
          </pre>
        </details>
      )}
      {(task.status === 'failed' || task.status === 'cancelled' || task.status === 'success') && (
        <RetryTaskButton key={`retry-${task.id}`} id={task.id} onRetried={handleChanged} />
      )}
      <Section title="Runs">
        <RunList key={task.id} taskId={task.id} polling={isActive(task.status) || task.schedule !== null} />
      </Section>
      {error && <ErrorAlert>Refresh failed: {error}</ErrorAlert>}
    </PageLayout>
  )
}
