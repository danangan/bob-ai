import { useState, type FormEvent, type ReactNode } from 'react'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { errorMessage } from '@/lib/errors'

interface Props {
  title: string
  description: string
  onSave: () => Promise<void>
  children: ReactNode
}

export function SettingsCard({ title, description, onSave, children }: Props) {
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved'>('idle')
  const [error, setError] = useState<string | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setStatus('saving')
    setError(null)
    try {
      await onSave()
      setStatus('saved')
    } catch (e) {
      setStatus('idle')
      setError(errorMessage(e))
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="flex flex-col gap-5" onSubmit={submit} onChange={() => setStatus('idle')}>
          {children}
          {error && (
            <ErrorAlert>{error}</ErrorAlert>
          )}
          <div className="flex items-center gap-3">
            <Button type="submit" disabled={status === 'saving'}>
              {status === 'saving' ? 'Saving…' : 'Save'}
            </Button>
            <span className="text-muted-foreground text-sm" role="status">
              {status === 'saved' && 'Saved'}
            </span>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
