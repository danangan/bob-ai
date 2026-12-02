import { useCallback, useEffect, useRef } from 'react'
import { cancelChat, deleteChat, getChat, isActive, listModels, sendMessage, updateChatModel } from '@/api'
import { DeleteButton } from '@/components/common/DeleteButton'
import { ModelSelect } from '@/components/common/ModelSelect'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import { Button } from '@/components/ui/button'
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
  const modelsFetcher = useCallback(() => listModels(), [])
  const { data: models, error: modelsError, refresh: refreshModels } = usePolling(modelsFetcher, POLL_MS)
  const bottomRef = useRef<HTMLDivElement>(null)

  const last = chat?.messages[chat.messages.length - 1]
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' })
  }, [last?.id, last?.status])

  if (!chat || !last) {
    return (
      <PageLayout title="Chat">
        {error ? <ErrorAlert>{error}</ErrorAlert> : <Skeleton className="h-96" />}
      </PageLayout>
    )
  }

  async function send(message: string) {
    await sendMessage(id, message)
    await refresh()
    onSent()
  }

  async function cancel() {
    await cancelChat(id)
    await refresh()
  }

  return (
    <PageLayout
      title={<span className="line-clamp-1 break-all">{chat.title}</span>}
      subtitle={
        <>
          {chat.repo && `${chat.repo} (${chat.base_branch}) · `}
          {chat.model}
        </>
      }
      actions={
        <>
          <ModelSelect
            models={models ?? null}
            value={chat.model}
            onChange={async (model) => {
              await updateChatModel(id, model)
              await refresh()
            }}
            error={modelsError}
            onRetry={refreshModels}
          />
          <DeleteButton
            title="Delete this chat?"
            description="This can't be undone. Its files stay in ~/.coding-agent/sandbox, and any branch or pull request it created stays on GitHub."
            disabledReason={last.status === 'running' ? "A chat can't be deleted during a reply" : undefined}
            onDelete={() => deleteChat(id)}
            onDeleted={onDeleted}
          />
        </>
      }
      footer={
        <div className="grid gap-3">
          {error && <ErrorAlert>Refresh failed: {error}</ErrorAlert>}
          {(last.status === 'pending' || last.status === 'running' || last.status === 'cancelling') && (
            <Button
              variant="outline"
              size="sm"
              className="justify-self-start"
              disabled={last.status === 'cancelling'}
              onClick={cancel}
            >
              {last.status === 'cancelling' ? 'Stopping…' : 'Stop'}
            </Button>
          )}
          <MessageInput onSend={send} disabled={isActive(last.status)} />
        </div>
      }
    >
      <div className="flex flex-col gap-6" aria-live="polite">
        {chat.messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}
        <div ref={bottomRef} />
      </div>
    </PageLayout>
  )
}
