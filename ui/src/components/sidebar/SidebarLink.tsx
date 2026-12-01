import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface Props {
  href: string
  active: boolean
  title?: string
  className?: string
  children: ReactNode
}

export function SidebarLink({ href, active, title, className, children }: Props) {
  return (
    <Button
      asChild
      variant="ghost"
      className={cn(
        'hover:bg-sidebar-accent/60 dark:hover:bg-sidebar-accent/60 w-full min-w-0 justify-start gap-3 font-normal',
        active && 'bg-sidebar-accent text-sidebar-accent-foreground',
        className,
      )}
    >
      <a href={href} title={title} aria-current={active ? 'page' : undefined}>
        {children}
      </a>
    </Button>
  )
}
