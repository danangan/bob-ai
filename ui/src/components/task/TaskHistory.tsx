import { listTasks } from '@/api'
import { describeCron } from '@/lib/schedule'
import { HistoryList, type FilterSelect } from '@/components/HistoryList'
import { StatusBadge } from '@/components/StatusBadge'
import { STATUS_LABELS } from '@/lib/status'

const SELECTS: FilterSelect[] = [
  {
    name: 'scheduled',
    label: 'Type',
    options: [
      { value: '', label: 'All types' },
      { value: 'false', label: 'One-time' },
      { value: 'true', label: 'Scheduled' },
    ],
  },
  {
    name: 'status',
    label: 'Status',
    options: [
      { value: '', label: 'All statuses' },
      ...Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label })),
    ],
  },
]

export function TaskHistory() {
  return (
    <HistoryList
      section="task"
      title="Task history"
      emptyText="No tasks yet."
      searchLabel="Search tasks"
      selects={SELECTS}
      fetchPage={listTasks}
      renderItem={(task) => (
        <>
          <div className="flex items-center justify-between gap-2">
            <span className="truncate text-sm font-medium">{task.title ?? task.repo}</span>
            <StatusBadge status={task.status} />
          </div>
          {task.title && (
            <span className="text-muted-foreground truncate text-xs">{task.repo}</span>
          )}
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
