import { useCallback } from 'react'
import { getTask } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { TaskForm } from './TaskForm'

interface Props {
  id: string
  onSaved: () => void
  onCancel: () => void
}

export function TaskEdit({ id, onSaved, onCancel }: Props) {
  const fetcher = useCallback(() => getTask(id), [id])
  // Loaded once, so polling doesn't overwrite what the user types
  const { data: task, error } = usePolling(fetcher, null)

  if (!task) {
    return (
      <PageLayout title="Edit task">
        {error ? <ErrorAlert>{error}</ErrorAlert> : <Skeleton className="h-96" />}
      </PageLayout>
    )
  }

  return <TaskForm key={task.id} task={task} onSaved={onSaved} onCancel={onCancel} />
}
