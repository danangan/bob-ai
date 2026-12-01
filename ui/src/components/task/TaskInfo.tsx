import type { Task } from '@/api'
import { describeCron } from '@/lib/schedule'

export function TaskInfo({ task }: { task: Task }) {
  return (
    <dl className="grid gap-1 text-sm [&>dd]:mb-3 [&>dd]:break-all">
      <dt className="text-muted-foreground">ID</dt>
      <dd className="font-mono">{task.id}</dd>
      {task.base_branch && (
        <>
          <dt className="text-muted-foreground">Base branch</dt>
          <dd className="font-mono">{task.base_branch}</dd>
        </>
      )}
      {task.model && (
        <>
          <dt className="text-muted-foreground">Model</dt>
          <dd className="font-mono">{task.model}</dd>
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
