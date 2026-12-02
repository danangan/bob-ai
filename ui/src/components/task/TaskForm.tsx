import { useState, type FormEvent } from 'react'
import { createTask, listModels, updateTask, type Repository, type Task, type TaskRequest } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { SidePanel } from '@/components/page/SidePanel'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useAction } from '@/hooks/useAction'
import { usePolling } from '@/hooks/usePolling'
import { fromCron, toCron, type Schedule } from '@/lib/schedule'
import { ModelSelect } from '@/components/common/ModelSelect'
import { RepoMultiSelect } from '@/components/common/RepoMultiSelect'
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

const browserTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone

interface Values {
  title: string
  instruction: string
  systemPrompt: string
  repos: Repository[]
  baseBranch: string
  model: string | undefined
  cron: string | null
  timezone: string
}

function toRequest(values: Values): TaskRequest {
  const { repos } = values
  return {
    title: values.title.trim() || undefined,
    instruction: values.instruction.trim(),
    system_prompt: values.systemPrompt.trim() || undefined,
    ...(repos.length > 0 && {
      repo: repos[0].full_name,
      repos: repos.map((r) => r.full_name),
      base_branch: values.baseBranch.trim() || repos[0].default_branch,
    }),
    model: values.model,
    ...(values.cron && { schedule: values.cron, timezone: values.timezone }),
  }
}

function initialValues(task: Task): Values {
  const baseBranch = task.base_branch ?? 'main'
  return {
    title: task.title ?? '',
    instruction: task.instruction,
    systemPrompt: task.system_prompt ?? '',
    repos: task.repos.map((full_name) => ({ full_name, default_branch: baseBranch })),
    baseBranch,
    model: task.model ?? undefined,
    cron: task.schedule,
    timezone: task.timezone ?? browserTimezone,
  }
}

interface Props {
  /** Edits this task instead of creating one. */
  task?: Task
  onSaved: (id: string) => void
  onCancel?: () => void
}

export function TaskForm({ task, onSaved, onCancel }: Props) {
  const [initial] = useState(() => (task ? initialValues(task) : null))
  const [title, setTitle] = useState(initial?.title ?? '')
  const [instruction, setInstruction] = useState(initial?.instruction ?? '')
  const [systemPrompt, setSystemPrompt] = useState(initial?.systemPrompt ?? '')
  const [repos, setRepos] = useState<Repository[]>(initial?.repos ?? [])
  const [baseBranch, setBaseBranch] = useState(initial?.baseBranch ?? 'main')
  const { data: models, error: modelsError, refresh: refreshModels } = usePolling(listModels, null)
  const [selectedModel, setSelectedModel] = useState<string | null>(initial?.model ?? null)
  const model = selectedModel ?? models?.default
  const [type, setType] = useState<TaskType>(initial?.cron ? 'scheduled' : 'one-time')
  const [schedule, setSchedule] = useState(
    () => (initial?.cron && fromCron(initial.cron, DEFAULT_SCHEDULE)) || DEFAULT_SCHEDULE,
  )
  // A schedule from the API that the picker can't show, until the user picks another
  const [customCron, setCustomCron] = useState(
    initial?.cron && !fromCron(initial.cron, DEFAULT_SCHEDULE) ? initial.cron : null,
  )
  const timezone = initial?.timezone ?? browserTimezone
  const { pending: submitting, error, run } = useAction()

  const request = toRequest({
    title,
    instruction,
    systemPrompt,
    repos,
    baseBranch,
    model,
    cron: type === 'scheduled' ? (customCron ?? toCron(schedule)) : null,
    timezone,
  })
  const unchanged = initial !== null && JSON.stringify(request) === JSON.stringify(toRequest(initial))
  const canSubmit = instruction.trim() !== '' && !unchanged
  const repo = repos[0] ?? null

  function selectRepos(next: Repository[]) {
    setRepos(next)
    if (next[0]) setBaseBranch(next[0].default_branch)
  }

  function changeSchedule(next: Schedule) {
    setCustomCron(null)
    setSchedule(next)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!canSubmit) return
    await run(async () => {
      onSaved(task ? (await updateTask(task.id, request)).id : (await createTask(request)).id)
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
            {task ? (submitting ? 'Saving…' : 'Save changes') : submitting ? 'Submitting…' : 'Create task'}
          </Button>
          {onCancel && (
            <Button type="button" variant="outline" size="lg" disabled={submitting} onClick={onCancel}>
              Cancel
            </Button>
          )}
        </div>
      }
    >
      <div className="grid min-w-0 gap-2">
        <RepoMultiSelect
          label="Repositories (optional)"
          value={repos}
          onChange={selectRepos}
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="base-branch">Base branch</Label>
        <Input
          id="base-branch"
          value={baseBranch}
          onChange={(e) => setBaseBranch(e.target.value)}
          placeholder={repo?.default_branch}
          disabled={!repo}
        />
      </div>
      <div className="grid gap-2">
        <Label asChild>
          <span>Type</span>
        </Label>
        <SegmentedControl label="Type" options={TYPES} value={type} onChange={setType} fill />
      </div>
      {type === 'scheduled' && (
        <>
          {customCron && (
            <p className="text-muted-foreground text-sm">
              Current schedule: <span className="font-mono">{customCron}</span> ({timezone}). Choosing
              another replaces it.
            </p>
          )}
          <SchedulePicker value={schedule} timezone={timezone} onChange={changeSchedule} />
        </>
      )}
    </SidePanel>
  )

  return (
    <form className="h-full" onSubmit={submit}>
      <PageLayout
        title={task ? 'Edit task' : 'New task'}
        subtitle={
          task
            ? 'Changes apply to the next run.'
            : 'By default, the agent works on the repo and opens a pull request.'
        }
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
        <details open={Boolean(initial?.systemPrompt) || undefined}>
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
