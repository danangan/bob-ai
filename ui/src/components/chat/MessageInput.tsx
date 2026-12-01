import { SendHorizontal } from 'lucide-react'
import { useState, type FormEvent, type KeyboardEvent } from 'react'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { useAction } from '@/hooks/useAction'

interface Props {
  onSend: (message: string) => Promise<void>
  disabled?: boolean
}

export function MessageInput({ onSend, disabled = false }: Props) {
  const [message, setMessage] = useState('')
  const { pending: sending, error, run } = useAction()
  const canSend = !disabled && !sending && message.trim() !== ''

  async function send() {
    if (!canSend) return
    await run(async () => {
      await onSend(message.trim())
      setMessage('')
    })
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
        <ErrorAlert>{error}</ErrorAlert>
      )}
      <div className="bg-card border-control focus-within:border-ring flex items-end gap-2 rounded-2xl border p-2 transition-colors">
        <Textarea
          aria-label="Message"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={onKeyDown}
          readOnly={sending}
          placeholder="Message the agent…"
          className="max-h-48 min-h-10 resize-none border-0 bg-transparent focus-visible:ring-0"
          autoFocus
        />
        <Button
          type="submit"
          size="icon"
          variant="ghost"
          className="text-brand hover:text-brand"
          disabled={!canSend}
          aria-label="Send"
        >
          <SendHorizontal className="size-5 fill-current" />
        </Button>
      </div>
      <p className="text-muted-foreground text-center text-xs">Enter to send, Shift+Enter for a new line</p>
    </form>
  )
}
