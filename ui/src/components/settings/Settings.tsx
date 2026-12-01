import { getConfig } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { GitHubSettings } from './GitHubSettings'
import { LLMSettings } from './LLMSettings'
import { SandboxSettings } from './SandboxSettings'
import { ServiceSettings } from './ServiceSettings'

export function Settings() {
  const { data: config, error, refresh } = usePolling(getConfig, null)

  return (
    <PageLayout title="Settings">
      {error && (
        <ErrorAlert>{error}</ErrorAlert>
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
    </PageLayout>
  )
}
