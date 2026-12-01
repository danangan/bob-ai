import { CircleStop, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { ConfirmButton } from '@/components/ConfirmButton'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { usePolling } from '@/hooks/usePolling'
import { getServiceStatus, restartService, stopService } from '@/service'

const POLL_MS = 3000

/** Shows nothing if the backend runs with the app. */
export function ServiceSettings() {
  const { data: status, error: statusError, refresh } = usePolling(getServiceStatus, POLL_MS)
  const [restarting, setRestarting] = useState(false)
  const [restartError, setRestartError] = useState<string | null>(null)

  if (!status && !statusError) return null

  async function restart() {
    setRestarting(true)
    setRestartError(null)
    try {
      await restartService()
      await refresh()
    } catch (e) {
      setRestartError(e instanceof Error ? e.message : String(e))
    } finally {
      setRestarting(false)
    }
  }

  async function stop() {
    await stopService()
    // Shows the screen to turn it on again
    window.location.reload()
  }

  const error = restartError ?? statusError
  const state = !status ? 'Unknown' : !status.on ? 'Off' : status.running ? 'Running' : 'Starting…'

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
          <dd>{state}</dd>
          {status && (
            <>
              <dt className="text-muted-foreground">Version</dt>
              <dd className="font-mono">{status.version}</dd>
            </>
          )}
        </dl>
        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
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
