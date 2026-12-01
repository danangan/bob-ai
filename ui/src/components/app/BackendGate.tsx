import { useEffect, useState, type ReactNode } from 'react'
import { checkHealth } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { getServiceStatus, startService, type ServiceStatus } from '@/service'

const RETRY_MS = 500
const SLOW_MS = 60_000

/** Waits for the API, which takes a while to load. A service may still be running the
 * version from before an update, which might not work with this UI. */
export function BackendGate({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false)
  const [slow, setSlow] = useState(false)
  const [service, setService] = useState<ServiceStatus | null>(null)
  const [starting, setStarting] = useState(false)

  useEffect(() => {
    const startedAt = Date.now()
    let timer: ReturnType<typeof setTimeout>
    let cancelled = false

    async function isReady() {
      const service = await getServiceStatus()
      if (cancelled) return false
      setService(service)
      if (service && !service.on) return false
      const { version } = await checkHealth()
      return !service || version === service.version
    }

    async function check() {
      const ready = await isReady().catch(() => false)
      if (cancelled) return
      if (ready) {
        setReady(true)
        return
      }
      setSlow(Date.now() - startedAt > SLOW_MS)
      timer = setTimeout(check, RETRY_MS)
    }

    check()
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [])

  if (ready) return children

  async function start() {
    setStarting(true)
    try {
      await startService()
    } catch {
      // It's also in the status
    } finally {
      setStarting(false)
    }
  }

  const changing = starting || service?.changing
  const error = !changing && service?.error
  const off = !changing && service?.on === false

  return (
    <div className="text-muted-foreground grid h-screen place-content-center justify-items-center gap-3 p-6 text-center text-sm">
      <p role="status">{off ? 'The background service is off.' : 'Starting the backend…'}</p>
      {error && (
        <Alert variant="destructive" className="max-w-xl text-left">
          <AlertDescription className="break-words">{error}</AlertDescription>
        </Alert>
      )}
      {(off || error) && (
        <Button size="sm" onClick={start}>
          {error ? 'Try again' : 'Start'}
        </Button>
      )}
      {slow && !off && (
        <p>This is taking longer than usual. Check api.log for errors (see the README).</p>
      )}
    </div>
  )
}
