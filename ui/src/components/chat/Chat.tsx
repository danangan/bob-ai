import { useCallback, useEffect, useRef } from 'react'
import { deleteChat, getChat, isActive, sendMessage } from '@/api'
import { DeleteButton } from '@/components/DeleteButton'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { ChatMessage } from './ChatMessage'
import { MessageInput } from './MessageInput'

const POLL_MS = 1500

interface Props {
  id: string
  onSent: () => void
  onDeleted: () => void
}

/** Use the chat ID as the key, so its state isn't kept when another chat opens. */
export function Chat({ id, onSent, onDeleted }: Props) {
  const fetcher = useCallback(() => getChat(id), [id])
  const { data: chat, error, refresh } = usePolling(fetcher, POLL_MS)
  const bottomRef = useRef<HTMLDivElement>(null)

  const last = chat?.messages[chat.messages.length - 1]
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' })
  }, [last?.id, last?.status])

  if (!chat || !last) {
    return error ? (
      <Alert variant="destructive" className="max-w-3xl">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    ) : (
      <Skeleton className="h-96 max-w-3xl" />
    )
  }

  async function send(message: string) {
    await sendMessage(id, message)
    await refresh()
    onSent()
  }

  return (
    <div className="flex h-full max-w-3xl flex-col gap-4">
      <header className="flex items-start gap-3 border-b pb-3">
        <div className="min-w-0">
          <h2 className="truncate font-medium">{chat.title}</h2>
          <p className="text-muted-foreground text-sm break-all">
            {chat.repo && `${chat.repo} (${chat.base_branch}) · `}
            {chat.model}
          </p>
        </div>
        <div className="ml-auto">
          <DeleteButton
            title="Delete this chat?"
            description="This can't be undone. Its files stay in ~/.coding-agent/sandbox, and any branch or pull request it created stays on GitHub."
            disabledReason={last.status === 'running' ? "A chat can't be deleted during a reply" : undefined}
            onDelete={() => deleteChat(id)}
            onDeleted={onDeleted}
          />
        </div>
      </header>
      <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto" aria-live="polite">
        {chat.messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}
        <div ref={bottomRef} />
      </div>
      {error && (
        <Alert variant="destructive">
          <AlertDescription>Refresh failed: {error}</AlertDescription>
        </Alert>
      )}
      <MessageInput onSend={send} disabled={isActive(last.status)} />
    </div>
  )
}
