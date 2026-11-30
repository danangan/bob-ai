import { useCallback } from 'react'
import { listTasks } from '@/api'
import { TaskDetail } from '@/components/TaskDetail'
import { TaskForm } from '@/components/TaskForm'
import { TaskList } from '@/components/TaskList'
import { taskHref, useHashRoute } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'

const LIST_POLL_MS = 5000

function App() {
  const route = useHashRoute()
  const { data: tasks, error, refresh } = usePolling(listTasks, LIST_POLL_MS)

  const onCreated = useCallback(
    (id: string) => {
      refresh()
      window.location.hash = taskHref(id)
    },
    [refresh],
  )

  const onDeleted = useCallback(() => {
    refresh()
    window.location.hash = '#/'
  }, [refresh])

  return (
    <div className="flex h-screen flex-col">
      <header className="border-b px-5 py-3">
        <h1 className="font-heading text-base font-semibold">Coding Agent</h1>
      </header>
      <div className="grid min-h-0 flex-1 grid-cols-1 grid-rows-[auto_1fr] md:grid-cols-[320px_1fr] md:grid-rows-1">
        <TaskList tasks={tasks} error={error} selectedId={route.page === 'task' ? route.id : null} />
        <main className="overflow-y-auto p-4 md:p-6">
          {route.page === 'task' ? (
            <TaskDetail id={route.id} onDeleted={onDeleted} />
          ) : (
            <TaskForm onCreated={onCreated} />
          )}
        </main>
      </div>
    </div>
  )
}

export default App
