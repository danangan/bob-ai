import type { Instance } from '@/api'
import { Badge } from '@/components/ui/badge'

export function InstanceStatus({ instance }: { instance: Instance }) {
  const enabled = instance.status === 'enabled'
  return (
    <>
      <Badge variant={enabled ? 'default' : 'secondary'}>{enabled ? 'Enabled' : 'Disabled'}</Badge>
      {enabled && instance.problems.length > 0 && <Badge variant="destructive">Not working</Badge>}
    </>
  )
}
