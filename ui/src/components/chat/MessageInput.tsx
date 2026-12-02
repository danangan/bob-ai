import { ArrowUp, Square } from 'lucide-react'
import { useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { useAction } from '@/hooks/useAction'
import { cn } from '@/lib/utils'

export type ReplyState = 'idle' | 'active' | 'stopping'

interface Props {
  onSend: (message: string) => Promise<void>
  disabled?: boolean
  /** Bottom left, inside the box. */
  toolbar?: ReactNode
  onStop?: () => Promise<void>
  replyState?: ReplyState
}

const SEND_HINT = 'Enter to send, Shift+Enter for a new line'

export function MessageInput({ onSend, disabled = false, toolbar, onStop, replyState = 'idle' }: Props) {
  const [message, setMessage] = useState('')
  const { pending: sending, error, run } = useAction()
  const stop = useAction()
  const canSend = !disabled && !sending && message.trim() !== ''
  const showStop = onStop !== undefined && replyState !== 'idle'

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

  const stopping = replyState === 'stopping' || stop.pending
  const filled =
    'bg-brand text-background hover:bg-brand/85 disabled:bg-muted disabled:text-muted-foreground disabled:opacity-100'

  return (
    <form className="flex flex-col gap-2" onSubmit={submit}>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {stop.error && <ErrorAlert>Couldn't stop the reply: {stop.error}</ErrorAlert>}
      <div className="bg-card border-control focus-within:border-ring focus-within:ring-ring/50 grid gap-1 rounded-2xl border p-2 transition-colors focus-within:ring-3">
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
        <div className="flex min-w-0 items-center gap-2">
          <div className="min-w-0 flex-1">{toolbar}</div>
          {showStop ? (
            <Button
              type="button"
              size="icon-sm"
              className="bg-foreground text-background hover:bg-foreground/85 rounded-full disabled:opacity-60"
              disabled={stopping}
              aria-label={stopping ? 'Stopping…' : 'Stop'}
              title={stopping ? 'Stopping…' : 'Stop'}
              onClick={() => stop.run(onStop)}
            >
              <Square className="size-3.5 fill-current" />
            </Button>
          ) : (
            <Button
              type="submit"
              size="icon-sm"
              className={cn('rounded-full', filled)}
              disabled={!canSend}
              aria-label="Send"
              title={SEND_HINT}
            >
              <ArrowUp className="size-4" />
            </Button>
          )}
        </div>
      </div>
    </form>
  )
}
