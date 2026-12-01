import { PageLayout } from '@/components/page/PageLayout'
import { Button } from '@/components/ui/button'
import { settingsPageHref, type SettingsPage, type VariableTarget } from '@/hooks/useHashRoute'
import { GeneralSettings } from './GeneralSettings'
import { IntegrationSettings } from './integrations/IntegrationSettings'
import { VariableSettings } from './variables/VariableSettings'

const PAGES: { page: SettingsPage; label: string }[] = [
  { page: 'general', label: 'General' },
  { page: 'variables', label: 'Secrets and variables' },
  { page: 'integrations', label: 'Integrations' },
]

interface Props {
  page: SettingsPage
  target: VariableTarget | null
}

export function Settings({ page: current, target }: Props) {
  return (
    <PageLayout title="Settings">
      <nav aria-label="Settings" className="bg-muted flex flex-wrap gap-1 rounded-xl p-1">
        {PAGES.map(({ page, label }) => (
          <Button
            key={page}
            asChild
            size="sm"
            variant={page === current ? 'default' : 'ghost'}
            className="flex-1"
          >
            <a href={settingsPageHref(page)} aria-current={page === current ? 'page' : undefined}>
              {label}
            </a>
          </Button>
        ))}
      </nav>
      {current === 'general' && <GeneralSettings />}
      {current === 'variables' && <VariableSettings target={target} />}
      {current === 'integrations' && <IntegrationSettings />}
    </PageLayout>
  )
}
