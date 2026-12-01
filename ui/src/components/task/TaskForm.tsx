import { useState, type FormEvent } from 'react'
import { createTask, listModels, type Repository } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { SidePanel } from '@/components/page/SidePanel'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useAction } from '@/hooks/useAction'
import { usePolling } from '@/hooks/usePolling'
import { toCron, type Schedule } from '@/lib/schedule'
import { ModelSelect } from '@/components/common/ModelSelect'
import { RepoSelect } from '@/components/common/RepoSelect'
import { SchedulePicker } from './SchedulePicker'
import { SegmentedControl } from '@/components/common/SegmentedControl'

type TaskType = 'one-time' | 'scheduled'

const TYPES: { value: TaskType; label: string }[] = [
  { value: 'one-time', label: 'One-time' },
  { value: 'scheduled', label: 'Scheduled' },
]

const DEFAULT_SCHEDULE: Schedule = {
  frequency: 'daily',
  minute: 0,
  time: '09:00',
  weekdays: [1],
  monthDay: '1',
}

/** The most the API accepts. */
const MAX_TITLE_CHARS = 80
const MAX_PROMPT_CHARS = 20_000

const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone

export function TaskForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [title, setTitle] = useState('')
  const [instruction, setInstruction] = useState('')
  const [systemPrompt, setSystemPrompt] = useState('')
  const [repo, setRepo] = useState<Repository | null>(null)
  const [baseBranch, setBaseBranch] = useState('main')
  const { data: models, error: modelsError, refresh: refreshModels } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)
  const model = selectedModel ?? models?.default
  const [type, setType] = useState<TaskType>('one-time')
  const [schedule, setSchedule] = useState(DEFAULT_SCHEDULE)
  const { pending: submitting, error, run } = useAction()

  const hasPrompt = systemPrompt.trim() !== ''
  const canSubmit = instruction.trim() !== '' && (repo !== null || hasPrompt)

  function selectRepo(repo: Repository) {
    setRepo(repo)
    setBaseBranch(repo.default_branch)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!canSubmit) return
    await run(async () => {
      const { id } = await createTask({
        title: title.trim() || undefined,
        instruction: instruction.trim(),
        system_prompt: systemPrompt.trim() || undefined,
        ...(repo && {
          repo: repo.full_name,
          base_branch: baseBranch.trim() || repo.default_branch,
        }),
        model,
        ...(type === 'scheduled' && { schedule: toCron(schedule), timezone }),
      })
      onCreated(id)
    })
  }

  const panel = (
    <SidePanel
      title="Task options"
      highlight={
        <ModelSelect
          models={models}
          value={model ?? ''}
          onChange={setSelectedModel}
          error={modelsError}
          onRetry={refreshModels}
        />
      }
      footer={
        <div className="grid gap-3">
          {error && <ErrorAlert>{error}</ErrorAlert>}
          <Button type="submit" size="lg" disabled={submitting || !canSubmit}>
            {submitting ? 'Submitting…' : 'Create task'}
          </Button>
        </div>
      }
    >
      <div className="grid min-w-0 gap-2">
        <RepoSelect
          label={hasPrompt ? 'Repository (optional)' : 'Repository'}
          value={repo}
          onChange={selectRepo}
        />
        {repo && hasPrompt && (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="justify-self-start"
            onClick={() => setRepo(null)}
          >
            Clear repository
          </Button>
        )}
      </div>
      <div className="grid gap-2">
        <Label htmlFor="base-branch">Base branch</Label>
        <Input
          id="base-branch"
          value={baseBranch}
          onChange={(e) => setBaseBranch(e.target.value)}
          placeholder={repo?.default_branch}
          disabled={!repo && hasPrompt}
        />
      </div>
      <div className="grid gap-2">
        <Label asChild>
          <span>Type</span>
        </Label>
        <SegmentedControl label="Type" options={TYPES} value={type} onChange={setType} fill />
      </div>
      {type === 'scheduled' && (
        <SchedulePicker value={schedule} timezone={timezone} onChange={setSchedule} />
      )}
    </SidePanel>
  )

  return (
    <form className="h-full" onSubmit={submit}>
      <PageLayout
        title="New task"
        subtitle="By default, the agent works on the repo and opens a pull request."
        panel={panel}
      >
        <div className="grid gap-2">
          <Label htmlFor="title">Title (optional)</Label>
          <Input
            id="title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="A short name to find it by"
            maxLength={MAX_TITLE_CHARS}
          />
        </div>
        <div className="flex flex-1 flex-col gap-2">
          <Label htmlFor="instruction">Instruction</Label>
          <Textarea
            id="instruction"
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
            placeholder="Describe the change the agent should make…"
            className="bg-card min-h-48 flex-1 resize-none rounded-2xl p-4"
            required
          />
        </div>
        <details>
          <summary className="cursor-pointer text-sm font-medium">Advanced</summary>
          <div className="mt-4 grid gap-2">
            <Label htmlFor="system-prompt">System prompt (optional)</Label>
            <Textarea
              id="system-prompt"
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
              placeholder="You are a technical writer. Answer with a short summary…"
              maxLength={MAX_PROMPT_CHARS}
              aria-describedby="system-prompt-help"
              className="bg-card max-h-96 min-h-32 rounded-2xl p-4"
            />
            <p id="system-prompt-help" className="text-muted-foreground text-sm">
              Use your own to do something else. It replaces the steps for working on the repo and
              opening a pull request, so a repository is optional. The agent still gets its
              instructions for the sandbox and integrations.
            </p>
          </div>
        </details>
      </PageLayout>
    </form>
  )
}
