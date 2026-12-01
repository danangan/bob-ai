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
  // Only the fields it still has
  const [links, setLinks] = useState(() =>
    Object.fromEntries(
      integration.fields.map(({ key }) => [key, instance?.variables[key] ?? '']),
    ),
  )

  function submit(e: FormEvent) {
    e.preventDefault()
    const linked = Object.entries(links).filter(([, variable]) => variable)
    run(() =>
      onSave({
        name: name.trim(),
        status: instance?.status ?? 'enabled',
        variables: Object.fromEntries(linked),
      }),
    )
  }

  function renderOptions(field: IntegrationField) {
    const usable = variables.filter((variable) => variable.secret || !field.secret)
    const current = links[field.key]
    return (
      <>
        <option value="">
          {field.default === null ? 'Choose…' : `Use the default: ${field.default}`}
        </option>
        {current && !usable.some((variable) => variable.name === current) && (
          <option value={current}>{current} (can't be used)</option>
        )}
        {usable.map((variable) => (
          <option key={variable.name} value={variable.name}>
            {variable.name}
            {variable.secret && !field.secret ? ' (secret)' : ''}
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
          <NativeSelect
            id={`${id}-${field.key}`}
            className="max-w-full"
            value={links[field.key]}
            onChange={(e) => setLinks({ ...links, [field.key]: e.target.value })}
            aria-describedby={`${id}-${field.key}-help`}
            // A disabled one can be finished later
            required={field.required && instance?.status !== 'disabled'}
          >
            {renderOptions(field)}
          </NativeSelect>
          <p id={`${id}-${field.key}-help`} className="text-muted-foreground text-sm">
            {field.description}
            {field.secret && '. It has to be a secret'}
          </p>
        </div>
      ))}
      <p className="text-muted-foreground text-sm">
        If one isn't in the list, add it in{' '}
        <a className="text-brand underline underline-offset-4" href={settingsPageHref('variables')}>
          Secrets and variables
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
