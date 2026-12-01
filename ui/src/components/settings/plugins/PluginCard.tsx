import { CircleAlert, CircleCheck } from 'lucide-react'
import { updatePlugin, type Plugin } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Markdown } from '@/components/Markdown'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAction } from '@/hooks/useAction'
import { variableHref } from '@/hooks/useHashRoute'

interface Props {
  plugin: Plugin
  onChanged: () => Promise<void>
}

export function PluginCard({ plugin, onChanged }: Props) {
  const { pending, error, run } = useAction()
  const enabled = plugin.status === 'enabled'
  const ready = plugin.variables.every((variable) => !variable.problem)

  const toggle = () =>
    run(async () => {
      await updatePlugin(plugin.id, enabled ? 'disabled' : 'enabled')
      await onChanged()
    })

  return (
    <Card role="region" aria-label={plugin.name}>
      <CardHeader>
        <div className="flex items-center gap-3">
          <CardTitle>{plugin.name}</CardTitle>
          <Badge variant={enabled && ready ? 'default' : 'secondary'}>
            {!enabled ? 'Disabled' : ready ? 'Enabled' : 'Not set up'}
          </Badge>
          <Button
            size="sm"
            variant={enabled ? 'outline' : 'default'}
            className="ml-auto"
            // It can always be disabled
            disabled={pending || (!enabled && !ready)}
            onClick={toggle}
          >
            {enabled ? 'Disable' : 'Enable'}
          </Button>
        </div>
      </CardHeader>
      <CardContent className="grid gap-6">
        {error && <ErrorAlert>{error}</ErrorAlert>}
        {enabled && !ready && (
          <ErrorAlert>The agent can't use this plugin until everything below is set up.</ErrorAlert>
        )}
        <Markdown text={plugin.description} />
        <section className="grid gap-3">
          <h2 className="text-sm font-medium">Required secrets and variables</h2>
          <ul className="grid gap-3">
            {plugin.variables.map((variable) => (
              <li key={variable.name} className="flex flex-wrap items-center gap-3">
                {variable.problem ? (
                  <CircleAlert className="text-destructive size-4 shrink-0" aria-hidden />
                ) : (
                  <CircleCheck className="text-brand size-4 shrink-0" aria-hidden />
                )}
                <div className="min-w-40 flex-1 text-sm">
                  <p>
                    <span className="font-mono break-all">{variable.name}</span>
                    <span className="text-muted-foreground">
                      {variable.secret ? ' · Secret' : ' · Variable'}
                    </span>
                  </p>
                  <p className="text-muted-foreground">{variable.description}</p>
                  {variable.problem && <p className="text-destructive">{variable.problem}</p>}
                </div>
                <Button asChild variant="outline" size="sm">
                  <a
                    href={variableHref(variable)}
                    aria-label={`${variable.problem ? 'Set up' : 'Change'} ${variable.name}`}
                  >
                    {variable.problem ? 'Set up' : 'Change'}
                  </a>
                </Button>
              </li>
            ))}
          </ul>
        </section>
        <details>
          <summary className="cursor-pointer text-sm font-medium">
            Tools ({plugin.tools.length})
          </summary>
          <dl className="mt-3 grid gap-3 text-sm">
            {plugin.tools.map((tool) => (
              <div key={tool.name}>
                <dt className="font-mono">{tool.name}</dt>
                <dd className="text-muted-foreground break-words">{tool.description}</dd>
              </div>
            ))}
          </dl>
        </details>
      </CardContent>
    </Card>
  )
}
