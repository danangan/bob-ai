import { listChats } from '@/api'
import { HistoryList } from '@/components/HistoryList'

export function ChatHistory() {
  return (
    <HistoryList
      section="chat"
      title="Chat history"
      emptyText="No chats yet."
      fetchPage={listChats}
      renderItem={(chat) => (
        <>
          <span className="truncate text-sm font-medium">{chat.title}</span>
          {chat.repo && <span className="text-muted-foreground truncate text-sm">{chat.repo}</span>}
          <time className="text-muted-foreground text-xs">
            {new Date(chat.updated_at).toLocaleString()}
          </time>
        </>
      )}
    />
  )
}
