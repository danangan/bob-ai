import { useState } from 'react'
import { saveVariable, type Variable } from '@/api'
import { SegmentedControl } from '@/components/common/SegmentedControl'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import type { VariableTarget } from '@/hooks/useHashRoute'
import { cn } from '@/lib/utils'
import { SettingsCard } from '../SettingsCard'

type VariableType = 'secret' | 'variable'

const TYPES: { value: VariableType; label: string }[] = [
  { value: 'secret', label: 'Secret' },
  { value: 'variable', label: 'Variable' },
]

interface Props {
  target: VariableTarget | null
  variables: Variable[]
  onSaved: () => Promise<void>
}

/** Use the target as the key, so it's filled in again when it changes. */
export function VariableForm({ target, variables, onSaved }: Props) {
  const [type, setType] = useState<VariableType>(target?.secret === false ? 'variable' : 'secret')
  const [name, setName] = useState(target?.name ?? '')
  const [value, setValue] = useState(() => {
    const saved = variables.find((variable) => variable.name === target?.name)
    return (!target?.secret && saved?.value) || ''
  })
  const secret = type === 'secret'
  const existing = variables.find((variable) => variable.name === name)

  async function save() {
    // Copied values often end with a line break
    await saveVariable(name, { value: value.trim(), secret })
    // Choosing the same one again doesn't change the route, so it stays filled in
    if (!target) setName('')
    if (!target || secret) setValue('')
    await onSaved()
  }

  return (
    <SettingsCard
      title="Add or replace"
      description="Integrations can use these. Changes apply right away."
      onSave={save}
      unsavedKey={type}
    >
      <SegmentedControl label="Type" options={TYPES} value={type} onChange={setType} />
      <div className="grid gap-2">
        <Label htmlFor="variable-name">Name</Label>
        <Input
          id="variable-name"
          value={name}
          onChange={(e) => setName(e.target.value.toUpperCase())}
          placeholder="JIRA_API_TOKEN"
          pattern="[A-Z][A-Z0-9_]*"
          title="Use letters, numbers and underscores, starting with a letter"
          maxLength={100}
          autoComplete="off"
          spellCheck={false}
          className="font-mono"
          required
        />
        {existing && (
          <p className="text-muted-foreground text-sm">
            This replaces the saved {existing.secret ? 'secret' : 'variable'}.
          </p>
        )}
      </div>
      <div className="grid gap-2">
        <Label htmlFor="variable-value">Value</Label>
        {/* Unlike a password field, it keeps line breaks, such as in private keys */}
        <Textarea
          id="variable-value"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          maxLength={20_000}
          autoComplete="off"
          spellCheck={false}
          // Also scrolls to the form
          autoFocus={target !== null}
          className={cn('max-h-48 font-mono', secret && '[-webkit-text-security:disc]')}
          required
        />
      </div>
      {existing?.secret && !secret && (
        <div key={name} className="grid gap-2">
          <p className="text-destructive text-sm" role="status">
            {name} is saved as a secret. Save it as plain text? Anyone who can read the app's
            database could then see its value.
          </p>
          <Label className="cursor-pointer">
            <Checkbox required /> Yes, save it as plain text
          </Label>
        </div>
      )}
    </SettingsCard>
  )
}
