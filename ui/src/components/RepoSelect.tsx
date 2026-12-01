import { listRepos, type Repository } from '@/api'
import { usePolling } from '@/hooks/usePolling'
import { RemoteSelect } from './RemoteSelect'

interface Props {
  label?: string
  value: Repository | null
  onChange: (repo: Repository) => void
}

export function RepoSelect({ label = 'Repository', value, onChange }: Props) {
  const { data: repos, error, refresh } = usePolling(listRepos, null)
  const empty = repos?.length === 0

  function select(fullName: string) {
    const repo = repos?.find((r) => r.full_name === fullName)
    if (repo) onChange(repo)
  }

  return (
    <RemoteSelect
      id="repo"
      label={label}
      value={value?.full_name ?? ''}
      onChange={select}
      options={(repos ?? []).map((r) => ({ value: r.full_name, label: r.full_name }))}
      placeholder={
        repos?.length ? 'Select a repository' : error || empty ? 'No repositories' : 'Loading repositories…'
      }
      searchPlaceholder="Search repositories…"
      error={error ?? (empty ? 'Give the GitHub App access to a repository, then retry.' : null)}
      onRetry={refresh}
    />
  )
}
