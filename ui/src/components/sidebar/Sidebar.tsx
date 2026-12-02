import { Logo } from '@/components/app/Logo'
import { MenuDrawer } from './MenuDrawer'
import { SidebarContent, type SidebarProps } from './SidebarContent'

export function Sidebar(props: SidebarProps) {
  return (
    <>
      <MenuDrawer {...props} />
      <div className="text-sidebar-foreground hidden min-h-0 flex-col md:flex">
        <div className="px-5 py-4">
          <Logo />
        </div>
        <div className="min-h-0 flex-1">
          <SidebarContent {...props} />
        </div>
      </div>
    </>
  )
}
