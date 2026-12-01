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
      variant={active ? 'secondary' : 'ghost'}
      className={cn('w-full min-w-0 justify-start font-normal', className)}
    >
      <a href={href} title={title} aria-current={active ? 'page' : undefined}>
        {children}
      </a>
    </Button>
  )
}
