import { useState, type FormEvent } from 'react'
import { createTask, listModels, type Repository } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { usePolling } from '@/hooks/usePolling'
import { ModelSelect } from './ModelSelect'
import { RepoSelect } from './RepoSelect'

export function TaskForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [instruction, setInstruction] = useState('')
  const [repo, setRepo] = useState<Repository | null>(null)
  const [baseBranch, setBaseBranch] = useState('main')
  const { data: models, error: modelsError, refresh: refreshModels } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)
  const model = selectedModel ?? models?.default
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function selectRepo(repo: Repository) {
    setRepo(repo)
    setBaseBranch(repo.default_branch)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!repo) return
    setSubmitting(true)
    setError(null)
    try {
      const { id } = await createTask({
        instruction: instruction.trim(),
        repo: repo.full_name,
        base_branch: baseBranch.trim() || repo.default_branch,
        model,
      })
      onCreated(id)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Card className="max-w-3xl">
      <CardHeader>
        <CardTitle>New task</CardTitle>
        <CardDescription>The agent works on the repo and opens a pull request.</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="flex flex-col gap-5" onSubmit={submit}>
          <div className="grid items-start gap-4 sm:grid-cols-[2fr_1fr]">
            <RepoSelect value={repo} onChange={selectRepo} />
            <div className="grid gap-2">
              <Label htmlFor="base-branch">Base branch</Label>
              <Input
                id="base-branch"
                value={baseBranch}
                onChange={(e) => setBaseBranch(e.target.value)}
                placeholder={repo?.default_branch}
              />
            </div>
          </div>
          <ModelSelect
            models={models}
            value={model ?? ''}
            onChange={setSelectedModel}
            error={modelsError}
            onRetry={refreshModels}
          />
          <div className="grid gap-2">
            <Label htmlFor="instruction">Instruction</Label>
            <Textarea
              id="instruction"
              value={instruction}
              onChange={(e) => setInstruction(e.target.value)}
              placeholder="Describe the change the agent should make…"
              className="min-h-48"
              required
            />
          </div>
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          <Button type="submit" disabled={submitting || !repo} className="self-start">
            {submitting ? 'Submitting…' : 'Create task'}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
