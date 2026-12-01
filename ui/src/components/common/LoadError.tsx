import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'
import { ErrorAlert } from './ErrorAlert'

interface Props {
  onRetry: () => Promise<void>
  children: ReactNode
}

export function LoadError({ onRetry, children }: Props) {
  const { pending, run } = useAction()

  return (
    <div className="flex items-center gap-3">
      <ErrorAlert className="min-w-0 flex-1">{children}</ErrorAlert>
      <Button variant="outline" size="sm" disabled={pending} onClick={() => run(onRetry)}>
        Retry
      </Button>
    </div>
  )
}
