import { useState } from 'react'
import { createChat, listModels, type Repository } from '@/api'
import { ModelSelect } from '@/components/ModelSelect'
import { RepoSelect } from '@/components/RepoSelect'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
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

  return (
    <Card className="max-w-3xl">
      <CardHeader>
        <CardTitle>New chat</CardTitle>
        <CardDescription>
          Choose a repository to let the agent work on it. It's told to only push or open pull requests
          when you ask.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        <div className="grid items-start gap-4 sm:grid-cols-2">
          <div className="grid min-w-0 gap-2">
            <RepoSelect label="Repository (optional)" value={repo} onChange={setRepo} />
            {repo && (
              <Button variant="ghost" size="sm" className="justify-self-start" onClick={() => setRepo(null)}>
                Clear repository
              </Button>
            )}
          </div>
          <ModelSelect
            models={models}
            value={model ?? ''}
            onChange={setSelectedModel}
            error={error}
            onRetry={refresh}
          />
        </div>
        <MessageInput onSend={send} />
      </CardContent>
    </Card>
  )
}
