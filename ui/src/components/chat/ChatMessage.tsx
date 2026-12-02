import { Check, Copy, RotateCcw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { isActive, type ChatMessage as Message } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Linkify } from '@/components/common/Linkify'
import { Markdown } from '@/components/common/Markdown'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'

const COPIED_MS = 2000

function Steps({ steps, active }: { steps: string[]; active: boolean }) {
  if (steps.length === 0) return null
  return (
    <details className="text-muted-foreground text-xs">
      <summary className="cursor-pointer truncate">
        {active ? steps[steps.length - 1] : `${steps.length} ${steps.length === 1 ? 'step' : 'steps'}`}
      </summary>
      <ol className="mt-1 grid gap-1 font-mono">
        {steps.map((step, i) => (
          <li key={i} className="break-words whitespace-pre-wrap">
            {step}
          </li>
        ))}
      </ol>
    </details>
  )
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false)
  const { error, run } = useAction()

  useEffect(() => {
    if (!copied) return
    const timer = setTimeout(() => setCopied(false), COPIED_MS)
    return () => clearTimeout(timer)
  }, [copied])

  return (
    <>
      <Button
        variant="ghost"
        size="xs"
        className="text-muted-foreground"
        onClick={() =>
          run(async () => {
            await navigator.clipboard.writeText(text)
            setCopied(true)
          })
        }
      >
        {copied ? <Check /> : <Copy />}
        {copied ? 'Copied' : 'Copy'}
      </Button>
      {error && (
        <span className="text-destructive text-xs" role="alert">
          Couldn't copy: {error}
        </span>
      )}
    </>
  )
}

function RetryButton({ onRetry }: { onRetry: () => Promise<void> }) {
  const { pending, error, run } = useAction()
  return (
    <>
      <Button variant="ghost" size="xs" className="text-muted-foreground" disabled={pending} onClick={() => run(onRetry)}>
        <RotateCcw /> {pending ? 'Retrying…' : 'Retry'}
      </Button>
      {error && <ErrorAlert>{error}</ErrorAlert>}
    </>
  )
}

interface Props {
  message: Message
  /** Only given for the last reply, if it can be retried. */
  onRetry?: () => Promise<void>
}

export function ChatMessage({ message, onRetry }: Props) {
  const active = isActive(message.status)
  const failed = message.status === 'failed'
  const copyable = message.status === 'success' && message.content !== ''

  if (message.role === 'user') {
    return (
      <div className="bg-muted max-w-[85%] self-end rounded-2xl px-4 py-3 text-sm break-words whitespace-pre-wrap">
        {message.content}
      </div>
    )
  }

  return (
    <div className="grid w-full min-w-0 gap-2">
      <Steps steps={message.steps} active={active} />
      {active ? (
        <p className="text-muted-foreground animate-pulse text-sm" role="status">
          {message.status === 'pending' ? 'Waiting…' : message.status === 'cancelling' ? 'Stopping…' : 'Working…'}
        </p>
      ) : failed ? (
        <div className="bg-destructive/10 text-destructive justify-self-start rounded-2xl px-4 py-3 text-sm break-words whitespace-pre-wrap">
          {message.content ? <Linkify text={message.content} /> : 'No reply'}
        </div>
      ) : (
        <Markdown text={message.content || 'No reply'} />
      )}
      {(copyable || onRetry) && (
        <div className="-ml-2 flex flex-wrap items-center gap-1">
          {copyable && <CopyButton text={message.content} />}
          {onRetry && <RetryButton onRetry={onRetry} />}
        </div>
      )}
    </div>
  )
}
