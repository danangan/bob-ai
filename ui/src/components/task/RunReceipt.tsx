import type { Run } from '@/api'
import { Linkify } from '@/components/common/Linkify'

/** P1.1: a run receipt. Only what was actually reported is shown; everything else is
 *  marked "Not reported", never implied to have passed. */
export function RunReceipt({ run }: { run: Run }) {
  const failed = run.status === 'failed'
  return (
    <dl className="bg-muted grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 rounded-xl p-4 text-sm">
      <dt className="text-muted-foreground">Outcome</dt>
      <dd>{failed ? 'Failed' : run.status === 'success' ? 'Success' : run.status}</dd>
      <dt className="text-muted-foreground">Pull request</dt>
      <dd className="min-w-0 break-all">
        {run.pr_url ? <Linkify text={run.pr_url} /> : <span className="text-muted-foreground">Not reported</span>}
      </dd>
      <dt className="text-muted-foreground">Branch</dt>
      <dd className="text-muted-foreground">Not reported</dd>
      <dt className="text-muted-foreground">Changed files</dt>
      <dd className="text-muted-foreground">Not reported</dd>
      <dt className="text-muted-foreground">Checks run</dt>
      <dd className="text-muted-foreground">Not reported</dd>
    </dl>
  )
}
