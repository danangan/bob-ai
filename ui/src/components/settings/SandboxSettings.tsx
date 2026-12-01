import { useState } from 'react'
import { updateSandboxConfig, type SandboxConfig } from '@/api'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Label } from '@/components/ui/label'
import { SettingsCard } from './SettingsCard'

interface Props {
  saved: SandboxConfig
  onSaved: () => Promise<void>
}

export function SandboxSettings({ saved, onSaved }: Props) {
  const [enabled, setEnabled] = useState(saved.enabled)

  async function save() {
    await updateSandboxConfig({ enabled })
    await onSaved()
  }

  return (
    <SettingsCard
      title="Sandbox"
      description="Where the agent runs commands. Changes apply to tasks that haven't started yet."
      onSave={save}
    >
      <Label htmlFor="sandbox-enabled">
        <input
          id="sandbox-enabled"
          type="checkbox"
          className="accent-primary size-4"
          checked={enabled}
          onChange={(e) => setEnabled(e.target.checked)}
        />
        Run tasks in a Lima VM
      </Label>
      {!enabled && (
        <Alert variant="destructive">
          <AlertDescription>
            The agent will run commands directly on this computer, starting in a folder in
            ~/.coding-agent/sandbox. It isn't limited to that folder: it can read, change or delete anything
            you can, including your saved keys. Only use this with repositories and models you trust.
          </AlertDescription>
        </Alert>
      )}
    </SettingsCard>
  )
}
