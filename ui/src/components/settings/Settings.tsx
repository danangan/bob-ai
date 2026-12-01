import { PageLayout } from '@/components/page/PageLayout'
import type { SettingsPage, VariableTarget } from '@/hooks/useHashRoute'
import { SETTINGS_LABELS } from '@/lib/settings'
import { GeneralSettings } from './GeneralSettings'
import { IntegrationSettings } from './integrations/IntegrationSettings'
import { VariableSettings } from './variables/VariableSettings'

interface Props {
  page: SettingsPage
  target: VariableTarget | null
  integrationId: string | null
}

export function Settings({ page, target, integrationId }: Props) {
  return (
    <PageLayout title={SETTINGS_LABELS[page]}>
      {page === 'general' && <GeneralSettings />}
      {page === 'integrations' && <IntegrationSettings integrationId={integrationId} />}
      {page === 'variables' && <VariableSettings target={target} />}
    </PageLayout>
  )
}
