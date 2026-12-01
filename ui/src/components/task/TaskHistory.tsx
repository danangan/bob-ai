import { listTasks } from '@/api'
import { describeCron } from '@/lib/schedule'
import { HistoryList } from '@/components/HistoryList'
import { StatusBadge } from '@/components/StatusBadge'

export function TaskHistory() {
  return (
    <HistoryList
      section="task"
      title="Task history"
      emptyText="No tasks yet."
      fetchPage={listTasks}
      renderItem={(task) => (
        <>
          <div className="flex items-center justify-between gap-2">
            <span className="truncate text-sm font-medium">{task.repo}</span>
            <StatusBadge status={task.status} />
          </div>
          <p className="text-muted-foreground line-clamp-2 text-sm">{task.instruction}</p>
          {task.schedule && (
            <span className="text-muted-foreground text-xs">{describeCron(task.schedule)}</span>
          )}
          <time className="text-muted-foreground text-xs">
            {new Date(task.created_at).toLocaleString()}
          </time>
        </>
      )}
    />
  )
}
