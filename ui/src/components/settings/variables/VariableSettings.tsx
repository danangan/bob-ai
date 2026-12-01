import { useState } from 'react'
import { listVariables } from '@/api'
import { LoadError } from '@/components/common/LoadError'
import { Skeleton } from '@/components/ui/skeleton'
import type { VariableTarget } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'
import { VariableForm } from './VariableForm'
import { VariableList } from './VariableList'

export function VariableSettings({ target }: { target: VariableTarget | null }) {
  const { data: variables, error, refresh } = usePolling(listVariables, null)
  // Choosing the same one again doesn't change the route, but should still reset the form
  const [edits, setEdits] = useState(0)
  const countEdit = () => setEdits((count) => count + 1)

  return (
    <>
      {error && <LoadError onRetry={refresh}>{error}</LoadError>}
      {!variables && !error && [0, 1].map((i) => <Skeleton key={i} className="h-48" />)}
      {/* If they're out of date, an old value could be saved again */}
      {variables && !error && (
        <>
          <VariableForm
            key={target ? `${target.secret}:${target.name}:${edits}` : ''}
            target={target}
            variables={variables}
            onSaved={refresh}
          />
          <VariableList
            title="Secrets"
            description="Saved encrypted. Their values can be replaced, but not shown again."
            emptyText="No secrets yet."
            variables={variables.filter((variable) => variable.secret)}
            onEdit={countEdit}
            onDeleted={refresh}
          />
          <VariableList
            title="Variables"
            description="Saved as plain text. Use secrets for passwords, tokens and keys."
            emptyText="No variables yet."
            variables={variables.filter((variable) => !variable.secret)}
            onEdit={countEdit}
            onDeleted={refresh}
          />
        </>
      )}
    </>
  )
}
