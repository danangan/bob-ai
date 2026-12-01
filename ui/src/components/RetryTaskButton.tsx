import { RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { retryTask } from '@/api'
import { Button } from '@/components/ui/button'

interface Props {
  id: string
  onRetried: () => Promise<void>
}

export function RetryTaskButton({ id, onRetried }: Props) {
  const [retrying, setRetrying] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function retry() {
    setRetrying(true)
    setError(null)
    try {
      await retryTask(id)
      await onRetried()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setRetrying(false)
    }
  }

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
