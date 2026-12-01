import { deleteTasks, listTasks } from '@/api'
import { describeCron } from '@/lib/schedule'
import { HistoryList, type FilterSelect } from '@/components/history/HistoryList'
import { StatusBadge } from '@/components/task/StatusBadge'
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

export function TaskHistory({ onDeleted }: { onDeleted: () => void }) {
  return (
    <HistoryList
      section="task"
      title="Task history"
      emptyText="No tasks yet."
      searchLabel="Search tasks"
      selects={SELECTS}
      fetchPage={listTasks}
      getName={(task) => task.title ?? task.instruction}
      deleteItems={deleteTasks}
      deleteDescription="This can't be undone. It also deletes their schedules, runs and logs. Any branches or pull requests they created stay on GitHub. Tasks that are running are kept."
      onDeleted={onDeleted}
      renderItem={(task) => (
        <>
          <div className="flex items-center justify-between gap-2">
            <span className="truncate text-sm font-medium">{task.title ?? task.repo ?? 'Task'}</span>
            <StatusBadge status={task.status} />
          </div>
          {task.title && task.repo && (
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
