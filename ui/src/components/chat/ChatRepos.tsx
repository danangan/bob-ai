import { ChevronDown, FolderGit2 } from 'lucide-react'
import type { Chat } from '@/api'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

export function ChatRepos({ chat }: { chat: Chat }) {
  if (chat.repos.length <= 1) return chat.repo ? `${chat.repo} (${chat.base_branch})` : null
  return (
    <Popover>
      <PopoverTrigger className="hover:text-foreground focus-visible:ring-ring inline-flex items-center gap-1 rounded-sm focus-visible:ring-2 focus-visible:outline-none">
        Multiple repositories
        <ChevronDown className="size-3" />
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
