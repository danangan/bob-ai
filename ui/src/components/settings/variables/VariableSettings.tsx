import { listVariables } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import type { VariableTarget } from '@/hooks/useHashRoute'
import { usePolling } from '@/hooks/usePolling'
import { VariableForm } from './VariableForm'
import { VariableList } from './VariableList'

export function VariableSettings({ target }: { target: VariableTarget | null }) {
  const { data: variables, error, refresh } = usePolling(listVariables, null)

  return (
    <>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {!variables && !error && [0, 1].map((i) => <Skeleton key={i} className="h-48" />)}
      {variables && (
        <>
          <VariableForm
            key={target ? `${target.secret}:${target.name}` : ''}
            target={target}
            variables={variables}
            onSaved={refresh}
          />
          <VariableList
            title="Secrets"
            description="Saved encrypted. Their values can be replaced, but not shown again."
            emptyText="No secrets yet."
            variables={variables.filter((variable) => variable.secret)}
            onDeleted={refresh}
          />
          <VariableList
            title="Variables"
            description="Saved as plain text. Use secrets for passwords, tokens and keys."
            emptyText="No variables yet."
            variables={variables.filter((variable) => !variable.secret)}
            onDeleted={refresh}
          />
        </>
      )}
    </>
  )
}
