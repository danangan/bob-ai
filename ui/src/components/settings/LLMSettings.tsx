import { useState } from 'react'
import { updateLLMConfig, type LLMConfig } from '@/api'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { SAVED_SECRET } from './savedSecret'
import { SettingsCard } from './SettingsCard'

interface Props {
  saved: LLMConfig | null
  onSaved: () => Promise<void>
}

export function LLMSettings({ saved, onSaved }: Props) {
  const [apiUrl, setApiUrl] = useState(saved?.api_url ?? '')
  const [apiKey, setApiKey] = useState('')
  const keepsKey = saved?.api_url === apiUrl.trim()

  async function save() {
    await updateLLMConfig({
      api_url: apiUrl.trim(),
      api_key: apiKey.trim() || undefined,
    })
    setApiKey('')
    await onSaved()
  }

  return (
    <SettingsCard title="LLM server" description="The OpenAI-compatible server that runs the agent's model." onSave={save}>
      <div className="grid gap-2">
        <Label htmlFor="llm-api-url">API URL</Label>
        <Input
          id="llm-api-url"
          type="url"
          value={apiUrl}
          onChange={(e) => setApiUrl(e.target.value)}
          placeholder="https://api.openai.com/v1"
          required
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="llm-api-key">API key</Label>
        <Input
          id="llm-api-key"
          type="password"
          autoComplete="off"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder={keepsKey ? SAVED_SECRET : undefined}
          required={!keepsKey}
        />
      </div>
    </SettingsCard>
  )
}
