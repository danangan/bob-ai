import { useId, useState, type FormEvent } from 'react'
import type { Instance, InstanceSettings, Integration, IntegrationField, Variable } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { useAction } from '@/hooks/useAction'
import { settingsPageHref } from '@/hooks/useHashRoute'

interface Props {
  integration: Integration
  /** Adds a new one without it. */
  instance?: Instance
  variables: Variable[]
  saveLabel: string
  onSave: (settings: InstanceSettings) => Promise<void>
  onCancel: () => void
}

export function InstanceForm({
  integration,
  instance,
  variables,
  saveLabel,
  onSave,
  onCancel,
}: Props) {
  const id = useId()
  const { pending, error, run } = useAction()
  const [name, setName] = useState(instance?.name ?? '')
  const secretFields = integration.fields.filter((field) => field.secret)
  const staticFields = integration.fields.filter((field) => !field.secret)
  const [secretLinks, setSecretLinks] = useState(() =>
    Object.fromEntries(
      secretFields.map(({ key }) => [key, instance?.secrets[key] ?? '']),
    ),
  )
  const [staticValues, setStaticValues] = useState(() =>
    Object.fromEntries(
      staticFields.map(({ key }) => [key, instance?.static[key] ?? '']),
    ),
  )
  const secrets = variables.filter((variable) => variable.secret)

  function submit(e: FormEvent) {
    e.preventDefault()
    run(() =>
      onSave({
        name: name.trim(),
        status: instance?.status ?? 'enabled',
        secrets: Object.fromEntries(
          Object.entries(secretLinks).filter(([, value]) => value),
        ),
        static: Object.fromEntries(
          Object.entries(staticValues).filter(([, value]) => value),
        ),
      }),
    )
  }

  function renderOptions(field: IntegrationField) {
    const current = secretLinks[field.key]
    return (
      <>
        <option value="">Choose…</option>
        {current && !secrets.some((variable) => variable.name === current) && (
          <option value={current}>{current} (can't be used)</option>
        )}
        {secrets.map((variable) => (
          <option key={variable.name} value={variable.name}>
            {variable.name}
          </option>
        ))}
      </>
    )
  }

  return (
    <form
      className="bg-card grid gap-5 rounded-2xl p-4"
      aria-label={instance ? `Edit ${instance.name}` : 'Add instance'}
      onSubmit={submit}
    >
      <div className="grid gap-2">
        <Label htmlFor={`${id}-name`}>Name</Label>
        <Input
          id={`${id}-name`}
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Work"
          pattern="[A-Za-z0-9][A-Za-z0-9 _\-]*"
          title="Use English letters, numbers, spaces, hyphens and underscores"
          maxLength={30}
          aria-describedby={`${id}-name-help`}
          autoComplete="off"
          autoFocus
          required
        />
        <p id={`${id}-name-help`} className="text-muted-foreground text-sm">
          Such as the account or project it's for. The agent sees it, and it's part of its tools'
          names.
        </p>
      </div>
      {integration.fields.map((field) => (
        <div key={field.key} className="grid min-w-0 gap-2">
          <Label htmlFor={`${id}-${field.key}`}>{field.label}</Label>
          {field.secret ? (
            <NativeSelect
              id={`${id}-${field.key}`}
              className="max-w-full"
              value={secretLinks[field.key]}
              onChange={(e) => setSecretLinks({ ...secretLinks, [field.key]: e.target.value })}
              aria-describedby={`${id}-${field.key}-help`}
              required={field.required && instance?.status !== 'disabled'}
            >
              {renderOptions(field)}
            </NativeSelect>
          ) : (
            <Input
              id={`${id}-${field.key}`}
              value={staticValues[field.key]}
              onChange={(e) => setStaticValues({ ...staticValues, [field.key]: e.target.value })}
              placeholder={field.default ?? ''}
              aria-describedby={`${id}-${field.key}-help`}
              required={field.required && instance?.status !== 'disabled'}
            />
          )}
          <p id={`${id}-${field.key}-help`} className="text-muted-foreground text-sm">
            {field.description}
            {field.secret && '. It has to be a secret'}
          </p>
        </div>
      ))}
      <p className="text-muted-foreground text-sm">
        If a secret isn't in the list, add it in{' '}
        <a className="text-brand underline underline-offset-4" href={settingsPageHref('variables')}>
          Secrets
        </a>{' '}
        first, with any name.
      </p>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      <div className="flex gap-3">
        <Button type="submit" disabled={pending}>
          {pending ? 'Saving…' : saveLabel}
        </Button>
        <Button type="button" variant="outline" disabled={pending} onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
