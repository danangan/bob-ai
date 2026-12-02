import { useState } from 'react'
import { createChat, listModels, type Repository } from '@/api'
import { Logo } from '@/components/app/Logo'
import { ModelSelect } from '@/components/common/ModelSelect'
import { PageLayout } from '@/components/page/PageLayout'
import { SidePanel } from '@/components/page/SidePanel'
import { RepoMultiSelect } from '@/components/common/RepoMultiSelect'
import { usePolling } from '@/hooks/usePolling'
import { MessageInput } from './MessageInput'

export function NewChat({ onCreated }: { onCreated: (id: string) => void }) {
  const [repos, setRepos] = useState<Repository[]>([])
  const { data: models, error, refresh } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)
  const model = selectedModel ?? models?.default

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

  const panel = (
    <SidePanel
      title="Chat options"
      highlight={
        <ModelSelect
          models={models}
          value={model ?? ''}
          onChange={setSelectedModel}
          error={error}
          onRetry={refresh}
        />
      }
    >
      <div className="grid min-w-0 gap-2">
        <RepoMultiSelect label="Repositories (optional)" value={repos} onChange={setRepos} />
      </div>
    </SidePanel>
  )

  return (
    <PageLayout title="New chat" footer={<MessageInput onSend={send} />} panel={panel}>
      <div className="m-auto grid max-w-md justify-items-center gap-3 text-center">
        <Logo className="mb-3 size-14 rounded-2xl" />
        <p className="text-2xl font-medium">What can I help with?</p>
        <p className="text-muted-foreground text-sm">
          Choose a repository to let the agent work on it. It's told to only push or open pull requests
          when you ask.
        </p>
      </div>
    </PageLayout>
  )
}
