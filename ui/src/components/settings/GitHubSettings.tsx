import { useState } from 'react'
import {
  updateGitHubConfig,
  type GitHubAuthType,
  type GitHubConfig,
} from '@/api'
import { SegmentedControl } from '@/components/common/SegmentedControl'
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
  const [authType, setAuthType] = useState<GitHubAuthType>(saved?.auth_type ?? 'app')
  const [clientId, setClientId] = useState(saved?.app_client_id ?? '')
  const [privateKey, setPrivateKey] = useState('')
  const [apiToken, setApiToken] = useState('')
  const hasPrivateKey = saved?.auth_type === 'app'
  const hasApiToken = saved?.auth_type === 'token'

  async function save() {
    if (authType === 'app') {
      await updateGitHubConfig({
        auth_type: 'app',
        app_client_id: clientId.trim(),
        app_private_key: privateKey.trim() || undefined,
      })
      setPrivateKey('')
    } else {
      await updateGitHubConfig({
        auth_type: 'token',
        api_token: apiToken.trim() || undefined,
      })
      setApiToken('')
    }
    await onSaved()
  }

  return (
    <SettingsCard
      title="GitHub"
      description="Gives the agent access to your repositories, with a GitHub App or a personal access token."
      onSave={save}
      unsavedKey={authType}
    >
      <SegmentedControl
        label="GitHub authentication"
        options={[
          { value: 'app', label: 'GitHub App' },
          { value: 'token', label: 'API token' },
        ]}
        value={authType}
        onChange={setAuthType}
      />
      {authType === 'app' ? (
        <>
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
              placeholder={hasPrivateKey ? SAVED_SECRET : 'Paste the contents of the .pem file from GitHub'}
              className="max-h-48 font-mono"
              required={!hasPrivateKey}
            />
          </div>
        </>
      ) : (
        <div className="grid gap-2">
          <Label htmlFor="github-api-token">Personal access token</Label>
          <Input
            id="github-api-token"
            type="password"
            autoComplete="off"
            value={apiToken}
            onChange={(e) => setApiToken(e.target.value)}
            placeholder={hasApiToken ? SAVED_SECRET : 'ghp_… or github_pat_…'}
            required={!hasApiToken}
          />
          <p className="text-muted-foreground text-sm">
            Needs the <code>repo</code> scope, or Contents, Pull requests, and Issues write access for a
            fine-grained token.
          </p>
        </div>
      )}
    </SettingsCard>
  )
}
