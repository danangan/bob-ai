import { Menu } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Logo } from '@/components/app/Logo'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import type { Route } from '@/hooks/useHashRoute'
import { SidebarContent, type SidebarProps } from './SidebarContent'

/** Tailwind's md, where the sidebar is always shown. */
const WIDE = '(min-width: 48rem)'

/** In a narrow window, the sidebar is in a drawer, so it doesn't use half the height. */
export function MenuDrawer(props: SidebarProps) {
  // It's closed on any other page
  const [openOn, setOpenOn] = useState<Route | null>(null)

  useEffect(() => {
    const query = window.matchMedia(WIDE)
    const close = () => query.matches && setOpenOn(null)
    query.addEventListener('change', close)
    return () => query.removeEventListener('change', close)
  }, [])

  return (
    <header className="flex items-center gap-3 px-3 pt-2 font-semibold md:hidden">
      <Dialog
        open={openOn === props.route}
        onOpenChange={(open) => setOpenOn(open ? props.route : null)}
      >
        <DialogTrigger asChild>
          <Button variant="ghost" size="icon" aria-label="Menu" title="Menu">
            <Menu />
          </Button>
        </DialogTrigger>
        <DialogContent className="bg-sidebar top-0 left-0 block h-full w-72 max-w-[85vw] translate-x-0 translate-y-0 rounded-none p-0 pt-10 motion-reduce:animate-none sm:max-w-72">
          <DialogTitle className="sr-only">Menu</DialogTitle>
          <DialogDescription className="sr-only">Opens the app's pages.</DialogDescription>
          <SidebarContent
            {...props}
            // The page doesn't change if it's already open
            onNavigate={() => setOpenOn(null)}
          />
        </DialogContent>
      </Dialog>
      <Logo />
      Coding Agent
    </header>
  )
}
