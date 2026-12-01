import { SendHorizontal } from 'lucide-react'
import { useState, type FormEvent, type KeyboardEvent } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

interface Props {
  onSend: (message: string) => Promise<void>
  disabled?: boolean
}

export function MessageInput({ onSend, disabled = false }: Props) {
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const canSend = !disabled && !sending && message.trim() !== ''

  async function send() {
    if (!canSend) return
    setSending(true)
    setError(null)
    try {
      await onSend(message.trim())
      setMessage('')
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setSending(false)
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault()
    send()
  }

  function onKeyDown(e: KeyboardEvent) {
    // Enter also confirms text in input methods, e.g. for Japanese. Safari's WebView
    // ends the composition before keydown, but still reports key code 229.
    const composing = e.nativeEvent.isComposing || e.keyCode === 229
    if (e.key !== 'Enter' || e.shiftKey || composing) return
    e.preventDefault()
    send()
  }

  return (
    <form className="flex flex-col gap-2" onSubmit={submit}>
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      <div className="flex items-end gap-2">
        <Textarea
          aria-label="Message"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={onKeyDown}
          readOnly={sending}
          placeholder="Message the agent…"
          className="max-h-48"
          autoFocus
        />
        <Button type="submit" disabled={!canSend} aria-label="Send">
          <SendHorizontal />
        </Button>
      </div>
      <p className="text-muted-foreground text-xs">Enter to send, Shift+Enter for a new line</p>
    </form>
  )
}
