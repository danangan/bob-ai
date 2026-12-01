import { ArrowLeft, Plus } from 'lucide-react'
import { useState } from 'react'
import { createInstance, listVariables, type Integration } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Markdown } from '@/components/common/Markdown'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { settingsPageHref } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'
import { InstanceForm } from './InstanceForm'
import { InstanceItem } from './InstanceItem'

interface Props {
  integration: Integration
  onChanged: () => Promise<void>
}

export function IntegrationDetail({ integration, onChanged }: Props) {
  const { data: variables, error } = usePolling(listVariables, null)
  const [adding, setAdding] = useState(false)
  const { name, category, summary, description, instances, tools } = integration

  return (
    <>
      <div className="grid justify-items-start gap-3">
        <Button asChild variant="ghost" size="sm" className="-ml-3">
          <a href={settingsPageHref('integrations')}>
            <ArrowLeft /> All integrations
          </a>
        </Button>
        <div className="grid gap-1">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="text-lg font-medium">{name}</h2>
            <span className="text-muted-foreground text-sm">{category}</span>
          </div>
          <p className="text-sm">{summary}</p>
        </div>
      </div>
      <section className="grid gap-3" aria-labelledby="instances">
        <div className="flex flex-wrap items-center gap-3">
          <h3 id="instances" className="text-sm font-medium">
            Instances
          </h3>
          {!adding && (
            <Button
              size="sm"
              className="ml-auto"
              disabled={!variables}
              onClick={() => setAdding(true)}
            >
              <Plus /> Add instance
            </Button>
          )}
        </div>
        {error && <ErrorAlert>{error}</ErrorAlert>}
        {adding && variables && (
          <InstanceForm
            integration={integration}
            variables={variables}
            saveLabel="Add"
            onSave={async (settings) => {
              await createInstance(integration.id, settings)
              await onChanged()
              setAdding(false)
            }}
            onCancel={() => setAdding(false)}
          />
        )}
        {!adding && instances.length === 0 && (
          <p className="text-muted-foreground text-sm">
            There are none yet. Each one uses its own secrets and variables, so you can add one for
            each account or project.
          </p>
        )}
        {instances.length > 0 && (
          <ul className="grid gap-3">
            {instances.map((instance) => (
              <InstanceItem
                key={instance.id}
                integration={integration}
                instance={instance}
                variables={variables}
                onChanged={onChanged}
              />
            ))}
          </ul>
        )}
      </section>
      <details className="bg-card rounded-2xl p-4" open={instances.length === 0 || undefined}>
        <summary className="cursor-pointer text-sm font-medium">Setup instructions</summary>
        <div className="mt-4">
          <Markdown text={description} />
        </div>
      </details>
      <section className="grid gap-3" aria-labelledby="tools">
        <h3 id="tools" className="text-sm font-medium">
          Tools
        </h3>
        <p className="text-muted-foreground text-sm">
          Each instance has its own. The agent is told to only change something if you ask it to, but
          nothing enforces that. To prevent changes, use a token that can only read.
        </p>
        <ul className="bg-card grid divide-y rounded-2xl px-4 text-sm">
          {tools.map((tool) => (
            <li key={tool.name} className="grid gap-1 py-3">
              <span className="flex flex-wrap items-center gap-2">
                <span className="font-mono break-all">{tool.name}</span>
                {tool.makes_changes && <Badge variant="outline">Makes changes</Badge>}
              </span>
              <span className="text-muted-foreground break-words">{tool.description}</span>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
