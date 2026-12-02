import { Pencil } from 'lucide-react'
import { useState } from 'react'
import { deleteInstance, updateInstance, type Instance, type Integration, type Variable } from '@/api'
import { DeleteButton } from '@/components/common/DeleteButton'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'
import { InstanceForm } from './InstanceForm'
import { InstanceStatus } from './InstanceStatus'

interface Props {
  integration: Integration
  instance: Instance
  /** null until they're loaded. */
  variables: Variable[] | null
  onChanged: () => Promise<void>
}

export function InstanceItem({ integration, instance, variables, onChanged }: Props) {
  const { pending, error, run } = useAction()
  const [editing, setEditing] = useState(false)
  const { id, name, problems } = instance
  const enabled = instance.status === 'enabled'
  const action = enabled ? 'Disable' : 'Enable'

  const toggle = () =>
    run(async () => {
      const status = enabled ? 'disabled' : 'enabled'
      await updateInstance(id, { name, status, secrets: instance.secrets, static: instance.static })
      await onChanged()
    })

  if (editing && variables) {
    return (
      <li>
        <InstanceForm
          integration={integration}
          instance={instance}
          variables={variables}
          saveLabel="Save"
          onSave={async (settings) => {
            await updateInstance(id, settings)
            await onChanged()
            setEditing(false)
          }}
          onCancel={() => setEditing(false)}
        />
      </li>
    )
  }

  return (
    <li className="bg-card grid min-w-0 gap-3 rounded-2xl p-4 text-sm" aria-label={name}>
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-base font-medium break-words">{name}</h4>
        <InstanceStatus instance={instance} />
        <div className="ml-auto flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            aria-label={`${action} ${name}`}
            // It can always be disabled
            disabled={pending || (!enabled && problems.length > 0)}
            onClick={toggle}
          >
            {action}
          </Button>
          <Button
            variant="outline"
            size="sm"
            aria-label={`Edit ${name}`}
            disabled={!variables}
            onClick={() => setEditing(true)}
          >
            <Pencil /> Edit
          </Button>
          <DeleteButton
            accessibleLabel={`Delete ${name}`}
            title={`Delete ${name}?`}
            description="This can't be undone. It doesn't delete its secrets."
            onDelete={async () => {
              await deleteInstance(id)
              await onChanged()
            }}
            onDeleted={() => {}}
          />
        </div>
      </div>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {problems.length > 0 && (
        <ErrorAlert>
          {enabled ? "The agent can't use this: " : 'To enable this, fix: '}
          {problems.join('; ')}.
        </ErrorAlert>
      )}
      <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1">
        {integration.fields.map((field) => (
          <div key={field.key} className="contents">
            <dt className="text-muted-foreground">{field.label}</dt>
            <dd className="min-w-0 font-mono break-all">
              {(field.secret ? instance.secrets[field.key] : instance.static[field.key]) ?? (
                <span className="text-muted-foreground font-sans">
                  {field.default === null ? 'Not chosen' : `${field.default} (default)`}
                </span>
              )}
            </dd>
          </div>
        ))}
        <dt className="text-muted-foreground">Tools start with</dt>
        <dd className="min-w-0 font-mono break-all">{instance.tool_prefix}</dd>
      </dl>
    </li>
  )
}
