import { ListTodo, MessageSquare, Settings } from 'lucide-react'
import type { ChatSummary, Task } from '@/api'
import { StatusDot } from '@/components/StatusDot'
import { settingsHref, type Route } from '@/hooks/useHashRoute'
import { SidebarLink } from './SidebarLink'
import { SidebarSection } from './SidebarSection'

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
  return (
    <aside className="max-h-[40vh] min-h-0 overflow-y-auto border-b md:max-h-none md:border-r md:border-b-0">
      <nav className="flex flex-col gap-2 p-3" aria-label="Main">
        <SidebarSection
          section="chat"
          label="Chat"
          Icon={MessageSquare}
          route={route}
          recent={chats.data?.map((chat) => ({ id: chat.id, label: chat.title }))}
          error={chats.error}
        />
        <SidebarSection
          section="task"
          label="Task"
          Icon={ListTodo}
          route={route}
          recent={tasks.data?.map((task) => ({
            id: task.id,
            label: task.instruction,
            icon: <StatusDot status={task.status} />,
          }))}
          error={tasks.error}
        />
        <SidebarLink href={settingsHref} active={route.section === 'settings'} className="font-medium">
          <Settings /> Settings
        </SidebarLink>
      </nav>
    </aside>
  )
}
