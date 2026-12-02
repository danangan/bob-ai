import type { ModelList } from '@/api'
import { RemoteSelect } from './RemoteSelect'

interface Props {
  models: ModelList | null
  value: string
  onChange: (model: string) => void
  error: string | null
  onRetry: () => void
  compact?: boolean
}

export function ModelSelect({ models, value, onChange, error, onRetry, compact }: Props) {
  const names = models ? [...new Set([models.default, ...models.models])] : []

  return (
    <RemoteSelect
      id="model"
      label="Model"
      value={value}
      onChange={onChange}
      options={names.map((model) => ({
        value: model,
        label: model === models?.default ? `${model} (default)` : model,
      }))}
      placeholder={error ? 'Default model' : 'Loading models…'}
      searchPlaceholder="Search models…"
      error={error ?? models?.error ?? null}
      onRetry={onRetry}
      compact={compact}
    />
  )
}
