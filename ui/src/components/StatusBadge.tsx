import type { TaskStatus } from '@/api'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

const STYLES: Record<TaskStatus, string> = {
  pending: 'bg-muted text-muted-foreground',
  running: 'bg-amber-500/15 text-amber-700 dark:text-amber-400',
  success: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400',
  failed: 'bg-destructive/10 text-destructive',
}

export function StatusBadge({ status }: { status: TaskStatus }) {
  return <Badge className={cn('capitalize', STYLES[status])}>{status}</Badge>
}
