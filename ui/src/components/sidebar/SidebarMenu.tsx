import { ChevronRight, type LucideIcon } from 'lucide-react'
import { useId, useState } from 'react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { SidebarLink } from './SidebarLink'

interface Props {
  label: string
  Icon: LucideIcon
  links: { label: string; href: string; active: boolean }[]
}

export function SidebarMenu({ label, Icon, links }: Props) {
  const [open, setOpen] = useState(true)
  const contentId = useId()

  return (
    <div className="col-span-2 md:col-span-1">
      <Button
        variant="ghost"
        className={cn(
          'hover:bg-sidebar-accent/60 dark:hover:bg-sidebar-accent/60 w-full justify-start gap-3 font-normal aria-expanded:bg-transparent',
          // Otherwise, nothing would show which page is open
          !open && links.some((link) => link.active) && 'bg-sidebar-accent aria-expanded:bg-sidebar-accent',
        )}
        aria-expanded={open}
        aria-controls={contentId}
        onClick={() => setOpen(!open)}
      >
        <Icon /> {label}
        <ChevronRight className={cn('text-muted-foreground ml-auto', open && 'rotate-90')} />
      </Button>
      <div id={contentId} hidden={!open}>
        <ul
          className="border-sidebar-border mt-1 ml-5.5 grid grid-cols-2 gap-1 border-l pl-2 md:grid-cols-1"
          aria-label={label}
        >
          {links.map((link) => (
            <li key={link.href} className="min-w-0">
              <SidebarLink href={link.href} active={link.active}>
                <span className="truncate">{link.label}</span>
              </SidebarLink>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
