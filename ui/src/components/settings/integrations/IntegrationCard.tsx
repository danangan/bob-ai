import { CircleAlert, CircleCheck } from 'lucide-react'
import { useState } from 'react'
import { updateIntegration, type Integration } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Markdown } from '@/components/common/Markdown'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAction } from '@/hooks/useAction'
import { variableHref } from '@/hooks/useHashRoute'

interface Props {
  integration: Integration
  onChanged: () => Promise<void>
}

export function IntegrationCard({ integration, onChanged }: Props) {
  const { pending, error, run } = useAction()
  const enabled = integration.status === 'enabled'
  const ready = integration.variables.every((variable) => !variable.problem)
  const action = enabled ? 'Disable' : 'Enable'
  // Each `Set up` link leaves the page, so it's still open on the way back
  const [setupOpen, setSetupOpen] = useState(
    !ready && (enabled || integration.variables.some((variable) => !variable.problem)),
  )

  const toggle = () =>
    run(async () => {
      await updateIntegration(integration.id, enabled ? 'disabled' : 'enabled')
      await onChanged()
    })

  return (
    <Card role="region" aria-label={integration.name}>
      <CardHeader>
        <div className="flex flex-wrap items-center gap-3">
          <CardTitle>{integration.name}</CardTitle>
          <Badge variant={enabled ? 'default' : 'secondary'}>{enabled ? 'Enabled' : 'Disabled'}</Badge>
          <Button
            size="sm"
            variant={enabled ? 'outline' : 'default'}
            className="ml-auto"
            aria-label={`${action} ${integration.name}`}
            // It can always be disabled
            disabled={pending || (!enabled && !ready)}
            onClick={toggle}
          >
            {action}
          </Button>
        </div>
      </CardHeader>
      <CardContent className="grid gap-4">
        {error && <ErrorAlert>{error}</ErrorAlert>}
        {!ready &&
          (enabled ? (
            <ErrorAlert>The agent can't use this integration until it's set up.</ErrorAlert>
          ) : (
            <p className="text-muted-foreground">Set this integration up to enable it.</p>
          ))}
        <details open={setupOpen} onToggle={(e) => setSetupOpen(e.currentTarget.open)}>
          <summary className="cursor-pointer text-sm font-medium">Setup instructions</summary>
          <div className="mt-4 grid gap-6">
            <Markdown text={integration.description} />
            <section className="grid gap-3">
              <h2 className="text-sm font-medium">Required secrets and variables</h2>
              <ul className="grid gap-3">
                {integration.variables.map((variable) => (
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
          </div>
        </details>
        <details>
          <summary className="cursor-pointer text-sm font-medium">
            Tools ({integration.tools.length})
          </summary>
          <dl className="mt-3 grid gap-3 text-sm">
            {integration.tools.map((tool) => (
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
