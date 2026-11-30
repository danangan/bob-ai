import { Plus } from 'lucide-react'
import type { Task } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Skeleton } from '@/components/ui/skeleton'
import { taskHref } from '@/hooks/useHashRoute'
import { cn } from '@/lib/utils'
import { StatusBadge } from './StatusBadge'

interface Props {
  tasks: Task[] | null
  error: string | null
  selectedId: string | null
}

export function TaskList({ tasks, error, selectedId }: Props) {
  return (
    <aside className="flex min-h-0 flex-col border-b md:border-r md:border-b-0">
      <div className="p-3">
        <Button asChild variant="outline" className="w-full">
          <a href="#/">
            <Plus /> New task
          </a>
        </Button>
      </div>
      {/* Radix's display: table wrapper would grow with long repo names */}
      <ScrollArea className="max-h-[40vh] min-h-0 flex-1 md:max-h-none [&>[data-slot=scroll-area-viewport]>div]:block!">
        <div className="flex flex-col gap-1 px-3 pb-3">
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          {!tasks && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
          {tasks?.length === 0 && <p className="text-muted-foreground p-2 text-sm">No tasks yet.</p>}
          {tasks?.map((t) => (
            <a
              key={t.id}
              href={taskHref(t.id)}
              className={cn(
                'hover:bg-muted flex flex-col gap-1 rounded-lg p-2.5',
                t.id === selectedId && 'bg-muted',
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="truncate text-sm font-medium">{t.repo}</span>
                <StatusBadge status={t.status} />
              </div>
              <p className="text-muted-foreground line-clamp-2 text-sm">{t.instruction}</p>
              <time className="text-muted-foreground text-xs">
                {new Date(t.created_at).toLocaleString()}
              </time>
            </a>
          ))}
        </div>
      </ScrollArea>
    </aside>
  )
}
