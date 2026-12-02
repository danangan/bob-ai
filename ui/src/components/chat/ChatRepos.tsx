import { ChevronDown, FolderGit2 } from 'lucide-react'
import type { Chat } from '@/api'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

export function ChatRepos({ chat }: { chat: Chat }) {
  if (!chat.repo) return null
  if (chat.repos.length <= 1) {
    return (
      <p className="text-muted-foreground flex h-8 min-w-0 items-center gap-2 px-2.5 text-sm">
        <FolderGit2 className="size-4 shrink-0" />
        <span className="truncate" title={`${chat.repo} (${chat.base_branch})`}>
          {chat.repo} ({chat.base_branch})
        </span>
      </p>
    )
  }
  return (
    <Popover>
      <PopoverTrigger className="text-muted-foreground hover:text-foreground hover:bg-accent focus-visible:ring-ring/50 inline-flex h-8 items-center gap-2 rounded-md px-2.5 text-sm focus-visible:ring-3 focus-visible:outline-none">
        <FolderGit2 className="size-4" />
        Multiple repositories
        <ChevronDown className="size-4" />
      </PopoverTrigger>
      <PopoverContent align="start" className="w-auto max-w-[min(28rem,90vw)] p-2">
        <p className="text-muted-foreground px-2 pb-1 text-xs">{chat.repos.length} repositories</p>
        <ul className="grid gap-0.5 text-sm">
          {chat.repos.map((repo) => (
            <li key={repo} className="flex min-w-0 items-center gap-2 rounded-sm px-2 py-1">
              <FolderGit2 className="text-muted-foreground size-3.5 shrink-0" />
              <span className="min-w-0 truncate" title={repo}>
                {repo}
              </span>
            </li>
          ))}
        </ul>
      </PopoverContent>
    </Popover>
  )
}
