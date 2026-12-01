import { History, ListPlus, Settings, Sparkles, SquarePen } from 'lucide-react'
import type { ChatSummary, Task } from '@/api'
import { Logo } from '@/components/app/Logo'
import { StatusDot } from '@/components/task/StatusDot'
import { historyHref, newHref, settingsPageHref, skillsHref, type Route } from '@/hooks/useHashRoute'
import { SETTINGS_LABELS, SETTINGS_PAGES } from '@/lib/settings'
import { RecentSection } from './RecentSection'
import { SidebarLink } from './SidebarLink'
import { SidebarMenu } from './SidebarMenu'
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
  const historySection = 'view' in route && route.view === 'history' ? route.section : null
  const settingsPage = route.section === 'settings' ? route.page : null

  return (
    <div className="text-sidebar-foreground grid max-h-[50vh] min-h-0 grid-cols-[1fr_auto] grid-rows-[auto_minmax(0,1fr)] md:max-h-none md:grid-cols-1 md:grid-rows-[auto_minmax(0,1fr)_auto]">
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
          <SidebarMenu
            label="History"
            Icon={History}
            links={[
              { label: 'Chat', href: historyHref('chat'), active: historySection === 'chat' },
              { label: 'Task', href: historyHref('task'), active: historySection === 'task' },
            ]}
          />
          <SidebarLink href={skillsHref} active={route.section === 'skills'}>
            <Sparkles /> Skills
          </SidebarLink>
          <SidebarMenu
            label="Settings"
            Icon={Settings}
            links={SETTINGS_PAGES.map((page) => ({
              label: SETTINGS_LABELS[page],
              href: settingsPageHref(page),
              active: page === settingsPage,
            }))}
          />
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
