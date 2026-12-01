import type { ReactNode } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'

interface Props {
  className?: string
  children: ReactNode
}

export function ErrorAlert({ className, children }: Props) {
  return (
    <Alert variant="destructive" className={className}>
      <AlertDescription>{children}</AlertDescription>
    </Alert>
  )
}
