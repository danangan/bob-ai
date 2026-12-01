import { ListPlus, Settings, Sparkles, SquarePen } from 'lucide-react'
import type { ChatSummary, Task } from '@/api'
import { Logo } from '@/components/app/Logo'
import { StatusDot } from '@/components/task/StatusDot'
import { newHref, settingsHref, skillsHref, type Route } from '@/hooks/useHashRoute'
import { HistoryMenu } from './HistoryMenu'
import { RecentSection } from './RecentSection'
import { SidebarLink } from './SidebarLink'
import { ThemeSwitcher } from './ThemeSwitcher'

interface Recent<T> {
  data: T[] | null
  error: string | null
}

interface Props {
  route: Route
  chats: Recent<ChatSummary>
  tasks: Recent<Task>
}

export function Sidebar({ route, chats, tasks }: Props) {
  const newSection = 'view' in route && route.view === 'new' ? route.section : null

  return (
    <div className="text-sidebar-foreground grid max-h-[44vh] min-h-0 grid-cols-[1fr_auto] grid-rows-[auto_minmax(0,1fr)] md:max-h-none md:grid-cols-1 md:grid-rows-[auto_minmax(0,1fr)_auto]">
      <div className="flex items-center gap-3 px-5 py-4 font-semibold">
        <Logo />
        Coding Agent
      </div>
      <nav
        className="col-span-2 row-start-2 flex flex-col gap-6 overflow-y-auto px-3 py-2 md:col-span-1"
        aria-label="Main"
      >
        <div className="grid grid-cols-2 gap-1 md:grid-cols-1">
          <SidebarLink href={newHref('chat')} active={newSection === 'chat'}>
            <SquarePen /> New chat
          </SidebarLink>
          <SidebarLink href={newHref('task')} active={newSection === 'task'}>
            <ListPlus /> New task
          </SidebarLink>
          <HistoryMenu route={route} className="col-span-2 md:col-span-1" />
          <SidebarLink href={skillsHref} active={route.section === 'skills'}>
            <Sparkles /> Skills
          </SidebarLink>
          <SidebarLink href={settingsHref} active={route.section === 'settings'}>
            <Settings /> Settings
          </SidebarLink>
        </div>
        <RecentSection
          section="chat"
          label="Recent chats"
          route={route}
          items={chats.data?.map((chat) => ({ id: chat.id, label: chat.title }))}
          error={chats.error}
        />
        <RecentSection
          section="task"
          label="Recent tasks"
          route={route}
          items={tasks.data?.map((task) => ({
            id: task.id,
            label: task.title ?? task.instruction,
            icon: <StatusDot status={task.status} />,
          }))}
          error={tasks.error}
        />
      </nav>
      <div className="border-sidebar-border col-start-2 row-start-1 mx-5 self-center md:col-start-1 md:row-start-3 md:border-t md:py-3">
        <ThemeSwitcher />
      </div>
    </div>
  )
}
