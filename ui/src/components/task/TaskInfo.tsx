import type { Task } from '@/api'
import { describeCron } from '@/lib/schedule'

export function TaskInfo({ task }: { task: Task }) {
  return (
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
      {task.schedule && (
        <>
          <dt className="text-muted-foreground">Schedule</dt>
          <dd>
            {describeCron(task.schedule)} ({task.timezone})
          </dd>
        </>
      )}
      {task.next_run_at && (
        <>
          <dt className="text-muted-foreground">Next run</dt>
          <dd>{new Date(task.next_run_at).toLocaleString()}</dd>
        </>
      )}
      <dt className="text-muted-foreground">Created</dt>
      <dd>{new Date(task.created_at).toLocaleString()}</dd>
      <dt className="text-muted-foreground">Updated</dt>
      <dd>{new Date(task.updated_at).toLocaleString()}</dd>
    </dl>
  )
}
