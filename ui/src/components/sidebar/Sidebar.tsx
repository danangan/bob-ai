import { History, ListPlus, ListTodo, Settings, SquarePen, type LucideIcon } from 'lucide-react'
import type { ChatSummary, Task } from '@/api'
import { Logo } from '@/components/Logo'
import { StatusDot } from '@/components/StatusDot'
import { historyHref, newHref, settingsHref, type Route } from '@/hooks/useHashRoute'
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

interface NavLink {
  label: string
  href: string
  Icon: LucideIcon
  isActive: (route: Route) => boolean
}

const LINKS: NavLink[] = [
  {
    label: 'New chat',
    href: newHref('chat'),
    Icon: SquarePen,
    isActive: (route) => route.section === 'chat' && route.view === 'new',
  },
  {
    label: 'Chat history',
    href: historyHref('chat'),
    Icon: History,
    isActive: (route) => route.section === 'chat' && route.view === 'history',
  },
  {
    label: 'New task',
    href: newHref('task'),
    Icon: ListPlus,
    isActive: (route) => route.section === 'task' && route.view === 'new',
  },
  {
    label: 'Task history',
    href: historyHref('task'),
    Icon: ListTodo,
    isActive: (route) => route.section === 'task' && route.view === 'history',
  },
  {
    label: 'Settings',
    href: settingsHref,
    Icon: Settings,
    isActive: (route) => route.section === 'settings',
  },
]

export function Sidebar({ route, chats, tasks }: Props) {
  return (
    <div className="text-sidebar-foreground grid max-h-[40vh] min-h-0 grid-cols-[1fr_auto] grid-rows-[auto_minmax(0,1fr)] md:max-h-none md:grid-cols-1 md:grid-rows-[auto_minmax(0,1fr)_auto]">
      <div className="flex items-center gap-3 px-5 py-4 font-semibold">
        <Logo />
        Coding Agent
      </div>
      <nav
        className="col-span-2 row-start-2 flex flex-col gap-6 overflow-y-auto px-3 py-2 md:col-span-1"
        aria-label="Main"
      >
        <div className="grid grid-cols-2 gap-1 md:grid-cols-1">
          {LINKS.map(({ label, href, Icon, isActive }) => (
            <SidebarLink key={href} href={href} active={isActive(route)}>
              <Icon /> {label}
            </SidebarLink>
          ))}
        </div>
        <RecentSection
          section="chat"
          label="Chats"
          route={route}
          items={chats.data?.map((chat) => ({ id: chat.id, label: chat.title }))}
          error={chats.error}
        />
        <RecentSection
          section="task"
          label="Tasks"
          route={route}
          items={tasks.data?.map((task) => ({
            id: task.id,
            label: task.instruction,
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
