import { Trash2 } from 'lucide-react'
import { useState, type MouseEvent } from 'react'
import { deleteTask, type Task } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'

interface Props {
  task: Task
  onDeleted: () => void
}

export function DeleteTaskButton({ task, onDeleted }: Props) {
  const [open, setOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const running = task.status === 'running'

  function changeOpen(open: boolean) {
    setOpen(open)
    setError(null)
  }

  async function confirm(e: MouseEvent) {
    // Keep the dialog open until the request finishes
    e.preventDefault()
    setDeleting(true)
    setError(null)
    try {
      await deleteTask(task.id)
      setOpen(false)
      onDeleted()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={changeOpen}>
      <span className="ml-auto" title={running ? "A running task can't be deleted" : undefined}>
        <AlertDialogTrigger asChild>
          <Button variant="destructive" size="sm" disabled={running}>
            <Trash2 /> Delete
          </Button>
        </AlertDialogTrigger>
      </span>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete this task?</AlertDialogTitle>
          <AlertDialogDescription>
            This can't be undone. Any branch or pull request it created stays on GitHub.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
          <AlertDialogAction variant="destructive" disabled={deleting} onClick={confirm}>
            {deleting ? 'Deleting…' : 'Delete task'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
