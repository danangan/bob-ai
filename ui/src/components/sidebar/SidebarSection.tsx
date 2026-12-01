import { ChevronRight, History, Plus, type LucideIcon } from 'lucide-react'
import { useId, useState, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { detailHref, historyHref, newHref, type Route, type Section } from '@/hooks/useHashRoute'
import { cn } from '@/lib/utils'
import { SidebarLink } from './SidebarLink'

export interface RecentItem {
  id: string
  label: string
  icon?: ReactNode
}

interface Props {
  section: Section
  label: string
  Icon: LucideIcon
  route: Route
  recent: RecentItem[] | undefined
  error: string | null
}

export function SidebarSection({ section, label, Icon, route, recent, error }: Props) {
  const [open, setOpen] = useState(true)
  const contentId = useId()
  const name = label.toLowerCase()
  const view = route.section === section ? route.view : null
  const selectedId = route.section === section && route.view === 'detail' ? route.id : null

  return (
    <section>
      <Button
        variant="ghost"
        className="w-full justify-start"
        aria-expanded={open}
        aria-controls={contentId}
        onClick={() => setOpen(!open)}
      >
        <Icon /> {label}
        <ChevronRight className={cn('text-muted-foreground ml-auto', open && 'rotate-90')} />
      </Button>
      <div id={contentId} hidden={!open} className="ml-4 border-l pl-2">
        <SidebarLink href={newHref(section)} active={view === 'new'}>
          <Plus /> New {name}
        </SidebarLink>
        <SidebarLink href={historyHref(section)} active={view === 'history'}>
          <History /> {label} history
        </SidebarLink>
        {error && (
          <p className="text-destructive px-2.5 py-1 text-xs break-words" role="alert">
            {error}
          </p>
        )}
        {recent && recent.length > 0 && (
          <ul className="ml-4 border-l pl-2" aria-label={`Recent ${name}s`}>
            {recent.map((item) => (
              <li key={item.id}>
                <SidebarLink
                  href={detailHref(section, item.id)}
                  active={item.id === selectedId}
                  title={item.label}
                >
                  {item.icon}
                  <span className="truncate">{item.label}</span>
                </SidebarLink>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
