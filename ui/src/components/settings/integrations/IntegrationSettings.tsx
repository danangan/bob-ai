import { listIntegrations } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { IntegrationCard } from './IntegrationCard'

export function IntegrationSettings() {
  const { data: integrations, error, refresh } = usePolling(listIntegrations, null)

  return (
    <>
      <p className="text-muted-foreground text-sm">
        Integrations give the agent more tools. Changes apply from the next task or chat reply.
      </p>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {!integrations && !error && <Skeleton className="h-40" />}
      {integrations?.map((integration) => (
        <IntegrationCard key={integration.id} integration={integration} onChanged={refresh} />
      ))}
    </>
  )
}
