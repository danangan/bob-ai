import { getConfig } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { GitHubSettings } from './GitHubSettings'
import { LLMSettings } from './LLMSettings'
import { SandboxSettings } from './SandboxSettings'
import { ServiceSettings } from './ServiceSettings'

export function Settings() {
  const { data: config, error, refresh } = usePolling(getConfig, null)

  return (
    <div className="flex max-w-3xl flex-col gap-6">
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      {!config && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-64" />)}
      {config && (
        <>
          <LLMSettings saved={config.llm} onSaved={refresh} />
          <GitHubSettings saved={config.github} onSaved={refresh} />
          <SandboxSettings saved={config.sandbox} onSaved={refresh} />
        </>
      )}
      {/* Doesn't need the API, so it can be used to fix it */}
      <ServiceSettings />
    </div>
  )
}
