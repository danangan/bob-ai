import { listPlugins } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { PluginCard } from './PluginCard'

export function PluginSettings() {
  const { data: plugins, error, refresh } = usePolling(listPlugins, null)

  return (
    <>
      <p className="text-muted-foreground text-sm">
        Plugins give the agent more tools. Changes apply from the next task or chat reply.
      </p>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {!plugins && !error && <Skeleton className="h-96" />}
      {plugins?.map((plugin) => (
        <PluginCard key={plugin.id} plugin={plugin} onChanged={refresh} />
      ))}
    </>
  )
}
