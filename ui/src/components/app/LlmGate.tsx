import { PlugZap, ServerCrash } from 'lucide-react'
import type { ReactNode } from 'react'
import { listModels, type ModelList } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { settingsPageHref } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'
import { useAction } from '@/hooks/useAction'

interface Props {
  /** The page's title, shown while checking and when the LLM server can't be used. */
  title: string
  children: (models: ModelList, refreshModels: () => Promise<void>) => ReactNode
}

function Blocked({
  icon,
  heading,
  children,
  actions,
}: {
  icon: ReactNode
  heading: string
  children: ReactNode
  actions: ReactNode
}) {
  return (
    <div className="m-auto grid max-w-md justify-items-center gap-4 py-10 text-center" role="alert">
      <span className="bg-muted text-muted-foreground grid size-12 place-items-center rounded-xl [&_svg]:size-6" aria-hidden>
        {icon}
      </span>
      <h2 className="text-lg font-semibold">{heading}</h2>
      <div className="text-muted-foreground grid gap-2 text-sm">{children}</div>
      <div className="flex flex-wrap justify-center gap-2">{actions}</div>
    </div>
  )
}

/** Renders the page only once the LLM server is set up and answers. The model list is
 *  the health check: it reaches the server with the saved URL and API key. */
export function LlmGate({ title, children }: Props) {
  const { data: models, error, refresh } = usePolling(listModels, null)
  const retry = useAction()
  const settings = (
    <Button asChild variant="outline">
      <a href={settingsPageHref('general')}>Open settings</a>
    </Button>
  )

  if (!models) {
    return (
      <PageLayout title={title}>
        {error ? (
          <ErrorAlert>{error}</ErrorAlert>
        ) : (
          <div className="grid gap-3" role="status" aria-label="Checking your LLM server">
            <p className="text-muted-foreground text-sm">Checking your LLM server…</p>
            <Skeleton className="h-64" />
          </div>
        )}
      </PageLayout>
    )
  }

  if (models.problem === 'not_configured') {
    return (
      <PageLayout title={title}>
        <Blocked
          icon={<PlugZap />}
          heading="Connect an LLM server to get started"
          actions={
            <Button asChild>
              <a href={settingsPageHref('general')}>Open settings</a>
            </Button>
          }
        >
          <p>
            loom.code runs chats and tasks on an OpenAI-compatible LLM server. Add its URL and API
            key in Settings.
          </p>
        </Blocked>
      </PageLayout>
    )
  }

  if (models.problem === 'unreachable') {
    return (
      <PageLayout title={title}>
        <Blocked
          icon={<ServerCrash />}
          heading="Can't reach your LLM server"
          actions={
            <>
              <Button disabled={retry.pending} onClick={() => retry.run(refresh)}>
                {retry.pending ? 'Trying again…' : 'Try again'}
              </Button>
              {settings}
            </>
          }
        >
          <p>
            loom.code couldn't connect to the LLM server in Settings. Check that its URL and API key
            are correct and that the server is running.
          </p>
          {models.error && <p className="font-mono text-xs break-words">{models.error}</p>}
        </Blocked>
      </PageLayout>
    )
  }

  return children(models, refresh)
}
