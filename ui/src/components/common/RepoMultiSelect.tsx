import { ChevronDown, FolderGit2 } from 'lucide-react'
import { useState } from 'react'
import { listRepos, type Repository } from '@/api'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import { Label } from '@/components/ui/label'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { usePolling } from '@/hooks/usePolling'
import { cn } from '@/lib/utils'

interface Props {
  label?: string
  value: Repository[]
  onChange: (repos: Repository[]) => void
  /** Hides the label and sizes the trigger to its content, e.g. for a toolbar. */
  compact?: boolean
}

const matches = (value: string, search: string) =>
  value.toLowerCase().includes(search.trim().toLowerCase()) ? 1 : 0

/** Multi-select: picking a repository toggles it and keeps the list open. */
export function RepoMultiSelect({ label = 'Repositories', value, onChange, compact = false }: Props) {
  const { data: repos, error, refresh } = usePolling(listRepos, null)
  const [open, setOpen] = useState(false)
  const empty = repos?.length === 0
  const selected = new Set(value.map((r) => r.full_name))

  function toggle(repo: Repository) {
    onChange(
      selected.has(repo.full_name)
        ? value.filter((r) => r.full_name !== repo.full_name)
        : [...value, repo],
    )
  }

  const summary =
    value.length === 0
      ? compact
        ? 'No repository'
        : 'Select repositories'
      : value.length === 1
        ? value[0].full_name
        : `${value.length} repositories`

  return (
    <div className={cn('grid min-w-0', compact ? 'gap-1' : 'gap-2')}>
      <Label htmlFor="repos" className={cn(compact && 'sr-only')}>
        {label}
      </Label>
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            id="repos"
            type="button"
            variant={compact ? 'ghost' : 'outline'}
            size={compact ? 'sm' : 'default'}
            role="combobox"
            aria-expanded={open}
            disabled={empty}
            className={cn(
              'min-w-0 justify-between font-normal',
              compact ? 'text-muted-foreground max-w-64 justify-self-start' : 'border-control w-full',
              value.length === 0 && 'text-muted-foreground',
            )}
          >
            {compact && <FolderGit2 />}
            <span className="truncate">{summary}</span>
            <ChevronDown className="text-muted-foreground" />
          </Button>
        </PopoverTrigger>
        <PopoverContent
          align="start"
          className={cn('p-0', compact ? 'w-72' : 'w-(--radix-popover-trigger-width)')}
        >
          <Command filter={matches} label={label}>
            <CommandInput placeholder="Search repositories…" />
            <CommandList>
              <CommandEmpty>No matches.</CommandEmpty>
              <CommandGroup>
                {(repos ?? []).map((repo) => (
                  <CommandItem
                    key={repo.full_name}
                    value={repo.full_name}
                    data-checked={selected.has(repo.full_name)}
                    onSelect={() => toggle(repo)}
                  >
                    <Checkbox
                      checked={selected.has(repo.full_name)}
                      className="pointer-events-none"
                      tabIndex={-1}
                    />
                    <span className="min-w-0 break-all">{repo.full_name}</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>
      {value.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {value.map((repo) => (
            <button
              key={repo.full_name}
              type="button"
              onClick={() => toggle(repo)}
              className="bg-muted hover:bg-destructive/10 hover:text-destructive rounded-md px-2 py-0.5 font-mono text-xs"
              title={`Remove ${repo.full_name}`}
            >
              {repo.full_name} ×
            </button>
          ))}
        </div>
      )}
      {error && (
        <div
          className={cn('text-destructive flex items-center justify-between gap-2', compact ? 'text-xs' : 'text-sm')}
          role="alert"
        >
          <span className="min-w-0 break-words">{error}</span>
          <Button type="button" variant="outline" size="sm" onClick={refresh}>
            Retry
          </Button>
        </div>
      )}
    </div>
  )
}
