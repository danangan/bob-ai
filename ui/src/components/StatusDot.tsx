import type { TaskStatus } from '@/api'
import { STATUS_LABELS } from '@/lib/status'
import { cn } from '@/lib/utils'

const COLORS: Record<TaskStatus, string> = {
  scheduled: 'bg-sky-500',
  pending: 'bg-muted-foreground',
  running: 'bg-amber-500 animate-pulse',
  success: 'bg-emerald-500',
  failed: 'bg-destructive',
  cancelling: 'bg-amber-500 animate-pulse',
  cancelled: 'bg-muted-foreground',
}

export function StatusDot({ status }: { status: TaskStatus }) {
  return (
    <span
      role="img"
      aria-label={STATUS_LABELS[status]}
      title={STATUS_LABELS[status]}
      className={cn('size-2 shrink-0 rounded-full', COLORS[status])}
    />
  )
}
