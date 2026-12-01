import type { TaskStatus } from '@/api'
import { Badge } from '@/components/ui/badge'
import { STATUS_LABELS } from '@/lib/status'

const STYLES: Record<TaskStatus, string> = {
  scheduled: 'bg-sky-500/15 text-sky-700 dark:text-sky-400',
  pending: 'bg-muted text-muted-foreground',
  running: 'bg-amber-500/15 text-amber-700 dark:text-amber-400',
  success: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400',
  failed: 'bg-destructive/10 text-destructive',
  cancelling: 'bg-amber-500/15 text-amber-700 dark:text-amber-400',
  cancelled: 'bg-muted text-muted-foreground',
}

export function StatusBadge({ status }: { status: TaskStatus }) {
  return <Badge className={STYLES[status]}>{STATUS_LABELS[status]}</Badge>
}
