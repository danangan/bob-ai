import { useState } from 'react'
import { createChat, listModels, type Repository } from '@/api'
import { LogoMark } from '@/components/app/Logo'
import { ModelSelect } from '@/components/common/ModelSelect'
import { modelProblem } from '@/lib/models'
import { RepoMultiSelect } from '@/components/common/RepoMultiSelect'
import { PageLayout } from '@/components/page/PageLayout'
import { usePolling } from '@/hooks/usePolling'
import { MessageInput } from './MessageInput'

export function NewChat({ onCreated }: { onCreated: (id: string) => void }) {
  const [repos, setRepos] = useState<Repository[]>([])
  const { data: models, error, refresh } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)
  const model = selectedModel ?? models?.default ?? undefined

  async function send(message: string) {
    const { id } = await createChat({
      message,
      repo: repos[0]?.full_name,
      repos: repos.map((r) => r.full_name),
      base_branch: repos[0]?.default_branch,
      model,
    })
    onCreated(id)
  }

  return (
    <PageLayout title="New chat">
      <div className="m-auto grid w-full max-w-2xl gap-6 py-6">
        <div className="grid justify-items-center gap-3 text-center">
          <LogoMark className="size-12" />
          <p className="text-2xl font-medium">What can I help with?</p>
        </div>
        <div className="grid gap-2">
          <MessageInput onSend={send} disabled={modelProblem(models) !== null} />
          <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
            <RepoMultiSelect compact label="Repositories (optional)" value={repos} onChange={setRepos} />
            <ModelSelect
              compact
              models={models}
              value={model ?? ''}
              onChange={setSelectedModel}
              error={error}
              onRetry={refresh}
            />
          </div>
          <p className="text-muted-foreground px-2.5 text-xs">
            Choose a repository to let the agent work on it. It only pushes or opens pull requests when
            you ask.
          </p>
        </div>
      </div>
    </PageLayout>
  )
}
