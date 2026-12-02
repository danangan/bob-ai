import { useCallback, useEffect, useRef } from 'react'
import { cancelChat, getChat, isActive, listModels, sendMessage, updateChatModel } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { ModelSelect } from '@/components/common/ModelSelect'
import { modelProblem } from '@/lib/models'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { ChatMessage } from './ChatMessage'
import { ChatOptions } from './ChatOptions'
import { ChatRepos } from './ChatRepos'
import { MessageInput, type ReplyState } from './MessageInput'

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
      <PageLayout>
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

  const replyState: ReplyState =
    last.status === 'cancelling' ? 'stopping' : isActive(last.status) ? 'active' : 'idle'
  const previous = chat.messages[chat.messages.length - 2]
  const canRetry =
    last.role === 'assistant' &&
    (last.status === 'failed' || last.status === 'cancelled') &&
    previous?.role === 'user'

  return (
    <PageLayout
      footer={
        <div className="mx-auto grid w-full max-w-2xl gap-2">
          {error && <ErrorAlert>Refresh failed: {error}</ErrorAlert>}
          <MessageInput
            onSend={send}
            disabled={isActive(last.status) || modelProblem(models) !== null}
            onStop={cancel}
            replyState={replyState}
          />
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
            <ChatRepos chat={chat} />
            <div className="ml-auto flex items-center gap-1">
              <ModelSelect
                compact
                models={models ?? null}
                value={chat.model}
                onChange={async (model) => {
                  await updateChatModel(id, model)
                  await refresh()
                }}
                error={modelsError}
                onRetry={refreshModels}
              />
              <ChatOptions
                chat={chat}
                deleteDisabledReason={
                  last.status === 'running' || last.status === 'cancelling'
                    ? "A chat can't be deleted during a reply"
                    : undefined
                }
                onRenamed={refresh}
                onDeleted={onDeleted}
              />
            </div>
          </div>
        </div>
      }
    >
      <h1 className="sr-only">{chat.title}</h1>
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-6" aria-live="polite">
        {chat.messages.map((message) => (
          <ChatMessage
            key={message.id}
            message={message}
            onRetry={message === last && canRetry ? () => send(previous.content) : undefined}
          />
        ))}
        <div ref={bottomRef} />
      </div>
    </PageLayout>
  )
}
