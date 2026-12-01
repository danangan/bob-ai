import { deleteChats, listChats } from '@/api'
import { HistoryList, type FilterSelect } from '@/components/history/HistoryList'

const SELECTS: FilterSelect[] = [
  {
    name: 'has_repo',
    label: 'Repository',
    options: [
      { value: '', label: 'All chats' },
      { value: 'true', label: 'With a repository' },
      { value: 'false', label: 'Without a repository' },
    ],
  },
]

export function ChatHistory({ onDeleted }: { onDeleted: () => void }) {
  return (
    <HistoryList
      section="chat"
      title="Chat history"
      emptyText="No chats yet."
      searchLabel="Search chats"
      selects={SELECTS}
      fetchPage={listChats}
      getName={(chat) => chat.title}
      deleteItems={deleteChats}
      deleteDescription="This can't be undone. Their files stay in ~/.coding-agent/sandbox, and any branches or pull requests they created stay on GitHub. Chats with a reply in progress are kept."
      onDeleted={onDeleted}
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
