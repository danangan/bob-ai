import { CircleStop, RotateCcw } from 'lucide-react'
import { ConfirmButton } from '@/components/common/ConfirmButton'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAction } from '@/hooks/useAction'
import { usePolling } from '@/hooks/usePolling'
import { getServiceStatus, restartService, stopService, type ServiceStatus } from '@/service'

const POLL_MS = 3000

function describe(status: ServiceStatus | null) {
  if (!status) return 'Unknown'
  if (!status.on) return 'Off'
  return status.running ? 'Running' : 'Starting…'
}

/** Shows nothing if the backend runs with the app. */
export function ServiceSettings() {
  const { data: status, error: statusError, refresh } = usePolling(getServiceStatus, POLL_MS)
  const { pending: restarting, error: restartError, run } = useAction()

  if (!status && !statusError) return null

  const restart = () =>
    run(async () => {
      await restartService()
      await refresh()
    })

  async function stop() {
    await stopService()
    // Shows the screen to turn it on again
    window.location.reload()
  }

  const error = restartError ?? statusError

  return (
    <Card>
      <CardHeader>
        <CardTitle>Background service</CardTitle>
        <CardDescription>
          Runs tasks and replies, including when this app is closed. It starts when you log in to
          this Mac.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4">
        <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-muted-foreground">Status</dt>
          <dd>{describe(status)}</dd>
          {status && (
            <>
              <dt className="text-muted-foreground">Version</dt>
              <dd className="font-mono">{status.version}</dd>
            </>
          )}
        </dl>
        {error && (
          <ErrorAlert>{error}</ErrorAlert>
        )}
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={restarting || !status?.on} onClick={restart}>
            <RotateCcw /> Restart
          </Button>
          <ConfirmButton
            Icon={CircleStop}
            label="Stop and remove"
            title="Stop the background service?"
            description="Tasks, schedules and chats stop until you start it again from this app. A run or reply in progress fails unless it finishes within 10 seconds. Your tasks, chats and settings are kept. Do this before you delete the app."
            confirmLabel="Stop and remove"
            pendingLabel="Stopping…"
            dismissLabel="Cancel"
            variant="destructive"
            onConfirm={stop}
          />
        </div>
        <p className="text-muted-foreground text-sm">
          Restarting lets a run or reply in progress finish first.
        </p>
      </CardContent>
    </Card>
  )
}
