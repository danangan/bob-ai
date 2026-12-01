import { ChevronRight } from 'lucide-react'
import { useState } from 'react'
import type { Integration } from '@/api'
import { SearchInput } from '@/components/common/SearchInput'
import { Badge } from '@/components/ui/badge'
import { NativeSelect } from '@/components/ui/native-select'
import { integrationHref } from '@/hooks/useHashRoute'
import { InstanceStatus } from './InstanceStatus'

const CARD = 'bg-card hover:bg-muted min-w-0 rounded-2xl p-4 text-sm'

function matches(integration: Integration, search: string) {
  const { name, category, summary, instances } = integration
  const text = [name, category, summary, ...instances.map((instance) => instance.name)].join(' ')
  return text.toLowerCase().includes(search.trim().toLowerCase())
}

function status({ instances }: Integration) {
  if (instances.length === 0) return null
  const enabled = instances.filter((instance) => instance.status === 'enabled').length
  if (instances.length === 1) return enabled ? 'Enabled' : 'Disabled'
  return `${enabled} of ${instances.length} enabled`
}

export function IntegrationCatalog({ integrations }: { integrations: Integration[] }) {
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const categories = [...new Set(integrations.map((integration) => integration.category))]
  const added = integrations.filter((integration) => integration.instances.length > 0)
  const found = integrations.filter(
    (integration) =>
      (!category || integration.category === category) && matches(integration, search),
  )

  return (
    <div className="grid gap-8">
      <p className="text-muted-foreground text-sm">
        Integrations give the agent more tools. Changes apply from the next task or chat reply.
      </p>
      {added.length > 0 && (
        <section className="grid gap-3" aria-labelledby="added-integrations">
          <h2 id="added-integrations" className="text-sm font-medium">
            Your instances
          </h2>
          <ul className="grid gap-2">
            {added.flatMap((integration) =>
              integration.instances.map((instance) => (
                <li key={instance.id} className="min-w-0">
                  <a
                    href={integrationHref(integration.id)}
                    className={`${CARD} flex flex-wrap items-center gap-x-3 gap-y-1`}
                  >
                    <span className="font-medium break-words">{instance.name}</span>
                    <span className="text-muted-foreground">{integration.name}</span>
                    <span className="ml-auto flex flex-wrap items-center gap-2">
                      <InstanceStatus instance={instance} />
                      <ChevronRight className="text-muted-foreground size-4" aria-hidden />
                    </span>
                  </a>
                </li>
              )),
            )}
          </ul>
        </section>
      )}
      <section className="grid gap-3" aria-labelledby="explore-integrations">
        <h2 id="explore-integrations" className="text-sm font-medium">
          Explore
        </h2>
        <div className="flex flex-wrap gap-3" role="search">
          <SearchInput label="Search integrations" value={search} onChange={setSearch} />
          <NativeSelect
            aria-label="Category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </NativeSelect>
        </div>
        {found.length === 0 && <p className="text-muted-foreground text-sm">No matches.</p>}
        <ul className="grid gap-3 sm:grid-cols-2">
          {found.map((integration) => (
            <li key={integration.id} className="min-w-0">
              <a
                href={integrationHref(integration.id)}
                className={`${CARD} flex h-full flex-col gap-2`}
              >
                <span className="flex flex-wrap items-center gap-2">
                  <span className="text-base font-medium">{integration.name}</span>
                  {status(integration) && <Badge variant="secondary">{status(integration)}</Badge>}
                </span>
                <span>{integration.summary}</span>
                <span className="text-muted-foreground mt-auto text-xs">{integration.category}</span>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
