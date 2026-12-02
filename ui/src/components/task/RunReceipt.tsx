import type { Run } from '@/api'
import { Linkify } from '@/components/common/Linkify'

/** A run's outcomes, as the agent reported them. Generic: a task can be anything, so this
 *  renders whatever labelled results were produced, not coding-specific fields. */
export function RunReceipt({ run }: { run: Run }) {
  const failed = run.status === 'failed'
  return (
    <dl className="bg-muted grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 rounded-xl p-4 text-sm">
      <dt className="text-muted-foreground">Outcome</dt>
      <dd>{failed ? 'Failed' : run.status === 'success' ? 'Success' : run.status}</dd>
      {run.results.length === 0 && (
        <>
          <dt className="text-muted-foreground">Results</dt>
          <dd className="text-muted-foreground">No outcomes reported</dd>
        </>
      )}
      {run.results.map((result, i) => (
        <div key={i} className="contents">
          <dt className="text-muted-foreground">{result.title}</dt>
          <dd className="min-w-0 break-all">
            <Linkify text={result.value} />
          </dd>
        </div>
      ))}
    </dl>
  )
}
