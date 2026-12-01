import { useState } from 'react'
import { createChat, listModels, type Repository } from '@/api'
import { Logo } from '@/components/app/Logo'
import { ModelSelect } from '@/components/common/ModelSelect'
import { PageLayout } from '@/components/page/PageLayout'
import { SidePanel } from '@/components/page/SidePanel'
import { RepoSelect } from '@/components/common/RepoSelect'
import { Button } from '@/components/ui/button'
import { usePolling } from '@/hooks/usePolling'
import { MessageInput } from './MessageInput'

export function NewChat({ onCreated }: { onCreated: (id: string) => void }) {
  const [repo, setRepo] = useState<Repository | null>(null)
  const { data: models, error, refresh } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)
  const model = selectedModel ?? models?.default

  async function send(message: string) {
    const { id } = await createChat({
      message,
      repo: repo?.full_name,
      base_branch: repo?.default_branch,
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
        <RepoSelect label="Repository (optional)" value={repo} onChange={setRepo} />
        {repo && (
          <Button variant="ghost" size="sm" className="justify-self-start" onClick={() => setRepo(null)}>
            Clear repository
          </Button>
        )}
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
