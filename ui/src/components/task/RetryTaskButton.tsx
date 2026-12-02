import { RotateCcw } from 'lucide-react'
import { retryTask } from '@/api'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'

interface Props {
  id: string
  onRetried: () => Promise<void>
  label?: string
  pendingLabel?: string
  variant?: 'default' | 'outline'
}

export function RetryTaskButton({
  id,
  onRetried,
  label = 'Retry',
  pendingLabel = 'Retrying…',
  variant = 'outline',
}: Props) {
  const { pending: retrying, error, run } = useAction()

  const retry = () =>
    run(async () => {
      await retryTask(id)
      await onRetried()
    })

  return (
    <div className="flex items-center gap-3">
      <Button variant={variant} size="sm" disabled={retrying} onClick={retry}>
        <RotateCcw /> {retrying ? pendingLabel : label}
      </Button>
      {error && (
        <span className="text-destructive text-sm" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}
