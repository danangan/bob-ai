import { useState } from 'react'
import type { Run } from '@/api'
import { formatDuration } from '@/lib/duration'
import { Linkify } from '@/components/common/Linkify'
import { Markdown } from '@/components/common/Markdown'
import { RunActivity } from './RunActivity'
import { RunReceipt } from './RunReceipt'
import { RunLogs } from './RunLogs'
import { SegmentedControl } from '@/components/common/SegmentedControl'
import { StatusBadge } from '@/components/task/StatusBadge'

type Tab = 'activity' | 'result' | 'logs'

interface Props {
  run: Run
  active: boolean
}

export function RunItem({ run, active }: Props) {
  // undefined until the user opens or closes a tab
  const [selected, setSelected] = useState<Tab | null>()
  const failed = run.status === 'failed'

  const tabs: { value: Tab; label: string }[] = [{ value: 'logs', label: 'Logs' }]
  if (active) tabs.unshift({ value: 'activity', label: 'Activity' })
  if (run.result) tabs.unshift({ value: 'result', label: failed ? 'Error' : 'Result' })
  const defaultTab = run.result ? 'result' : active ? 'activity' : null
  // The activity is replaced by the result when it ends
  const ended = selected === 'activity' && !active
  const tab = selected === undefined || ended ? defaultTab : selected

  return (
    <li className="bg-card grid min-w-0 gap-4 rounded-2xl p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <StatusBadge status={run.status} />
        <span className="text-muted-foreground font-mono text-xs break-all">{run.id}</span>
      </div>
      <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
        <dt className="text-muted-foreground">Started</dt>
        <dd>{new Date(run.started_at).toLocaleString()}</dd>
        {run.finished_at && (
          <>
            <dt className="text-muted-foreground">Completed</dt>
            <dd>
              {new Date(run.finished_at).toLocaleString()}{' '}
              <span className="text-muted-foreground">
                ({formatDuration(run.started_at, run.finished_at)})
              </span>
            </dd>
          </>
        )}
      </dl>
      <SegmentedControl
        label="Run details"
        options={tabs}
        value={tab}
        onChange={(clicked) => setSelected(clicked === tab ? null : clicked)}
      />
      {run.result && tab === 'result' && <RunReceipt run={run} />}
      {run.result &&
        tab === 'result' &&
        (failed ? (
          <pre className="bg-destructive/10 text-destructive rounded-xl p-4 text-sm break-words whitespace-pre-wrap">
            <Linkify text={run.result} />
          </pre>
        ) : (
          <div className="bg-muted min-w-0 rounded-xl p-4">
            <Markdown text={run.result} />
          </div>
        ))}
      {tab === 'activity' && <RunActivity run={run} />}
      {tab === 'logs' && <RunLogs id={run.id} active={active} />}
    </li>
  )
}
