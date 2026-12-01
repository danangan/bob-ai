import { RotateCcw } from 'lucide-react'
import { retryTask } from '@/api'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'

interface Props {
  id: string
  onRetried: () => Promise<void>
}

export function RetryTaskButton({ id, onRetried }: Props) {
  const { pending: retrying, error, run } = useAction()

  const retry = () =>
    run(async () => {
      await retryTask(id)
      await onRetried()
    })

  return (
    <div className="flex items-center gap-3">
      <Button variant="outline" size="sm" disabled={retrying} onClick={retry}>
        <RotateCcw /> {retrying ? 'Retrying…' : 'Retry'}
      </Button>
      {error && (
        <span className="text-destructive text-sm" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}
