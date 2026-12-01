import { useState } from 'react'
import { updateGitHubConfig, type GitHubConfig } from '@/api'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { SAVED_SECRET } from './savedSecret'
import { SettingsCard } from './SettingsCard'

interface Props {
  saved: GitHubConfig | null
  onSaved: () => Promise<void>
}

export function GitHubSettings({ saved, onSaved }: Props) {
  const [clientId, setClientId] = useState(saved?.app_client_id ?? '')
  const [privateKey, setPrivateKey] = useState('')

  async function save() {
    await updateGitHubConfig({
      app_client_id: clientId.trim(),
      app_private_key: privateKey.trim() || undefined,
    })
    setPrivateKey('')
    await onSaved()
  }

  return (
    <SettingsCard
      title="GitHub App"
      description="Gives the agent access to your repositories."
      onSave={save}
    >
      <div className="grid gap-2">
        <Label htmlFor="github-client-id">Client ID</Label>
        <Input
          id="github-client-id"
          value={clientId}
          onChange={(e) => setClientId(e.target.value)}
          required
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="github-private-key">Private key</Label>
        <Textarea
          id="github-private-key"
          autoComplete="off"
          spellCheck={false}
          value={privateKey}
          onChange={(e) => setPrivateKey(e.target.value)}
          placeholder={saved ? SAVED_SECRET : 'Paste the contents of the .pem file from GitHub'}
          className="max-h-48 font-mono"
          required={!saved}
        />
      </div>
    </SettingsCard>
  )
}
