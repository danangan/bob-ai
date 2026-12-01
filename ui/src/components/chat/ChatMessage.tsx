import { isActive, type ChatMessage as Message } from '@/api'
import { Linkify } from '@/components/common/Linkify'
import { Markdown } from '@/components/common/Markdown'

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

export function ChatMessage({ message }: { message: Message }) {
  const active = isActive(message.status)
  const failed = message.status === 'failed'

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
          {message.status === 'pending' ? 'Waiting…' : 'Working…'}
        </p>
      ) : failed ? (
        <div className="bg-destructive/10 text-destructive justify-self-start rounded-2xl px-4 py-3 text-sm break-words whitespace-pre-wrap">
          {message.content ? <Linkify text={message.content} /> : 'No reply'}
        </div>
      ) : (
        <Markdown text={message.content || 'No reply'} />
      )}
    </div>
  )
}
