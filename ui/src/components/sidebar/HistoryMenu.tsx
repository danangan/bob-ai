import { ChevronRight, History } from 'lucide-react'
import { useId, useState } from 'react'
import { Button } from '@/components/ui/button'
import { historyHref, type Route, type Section } from '@/hooks/useHashRoute'
import { cn } from '@/lib/utils'
import { SidebarLink } from './SidebarLink'

const LINKS: { section: Section; label: string }[] = [
  { section: 'chat', label: 'Chat' },
  { section: 'task', label: 'Task' },
]

export function HistoryMenu({ route, className }: { route: Route; className?: string }) {
  const [open, setOpen] = useState(true)
  const contentId = useId()
  const current = route.section !== 'settings' && route.view === 'history' ? route.section : null

  return (
    <div className={className}>
      <Button
        variant="ghost"
        className={cn(
          'hover:bg-sidebar-accent/60 dark:hover:bg-sidebar-accent/60 w-full justify-start gap-3 font-normal aria-expanded:bg-transparent',
          // Otherwise, nothing would show which page is open
          !open && current && 'bg-sidebar-accent aria-expanded:bg-sidebar-accent',
        )}
        aria-expanded={open}
        aria-controls={contentId}
        onClick={() => setOpen(!open)}
      >
        <History /> History
        <ChevronRight className={cn('text-muted-foreground ml-auto', open && 'rotate-90')} />
      </Button>
      <div id={contentId} hidden={!open}>
        <ul
          className="border-sidebar-border mt-1 ml-5.5 grid grid-cols-2 gap-1 border-l pl-2 md:grid-cols-1"
          aria-label="History"
        >
          {LINKS.map(({ section, label }) => (
            <li key={section}>
              <SidebarLink href={historyHref(section)} active={section === current}>
                {label}
              </SidebarLink>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
