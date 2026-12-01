import { useState } from 'react'
import { DeleteButton } from '@/components/common/DeleteButton'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import type { Section } from '@/hooks/useHashRoute'

interface Props {
  section: Section
  pageIds: string[]
  selected: ReadonlySet<string>
  /** How many there are on every page. */
  total: number
  description: string
  onSelect: (ids: string[], checked: boolean) => void
  /** The selection can't be changed until it's done, since it replaces it. */
  selectAll: { pending: boolean; error: string | null; run: () => void }
  onClear: () => void
  /** Returns how many were kept, because they're running. */
  onDelete: () => Promise<number>
}

export function BulkActions({
  section,
  pageIds,
  selected,
  total,
  description,
  onSelect,
  selectAll,
  onClear,
  onDelete,
}: Props) {
  const { pending, error } = selectAll
  const [kept, setKept] = useState(0)
  const count = selected.size
  const name = (n: number) => `${n} ${section}${n === 1 ? '' : 's'}`
  const onPage = pageIds.filter((id) => selected.has(id)).length
  const pageSelected = pageIds.length > 0 && onPage === pageIds.length

  return (
    <>
      <div className="flex min-h-8 flex-wrap items-center gap-x-3 gap-y-2" role="group" aria-label="Bulk actions">
        <label className="flex cursor-pointer items-center gap-2 p-2 text-sm">
          <Checkbox
            checked={pageSelected}
            indeterminate={onPage > 0 && !pageSelected}
            disabled={pending || pageIds.length === 0}
            onChange={(e) => onSelect(pageIds, e.target.checked)}
          />
          Select all on this page
        </label>
        {pageSelected && count < total && (
          <Button variant="outline" size="sm" disabled={pending} onClick={selectAll.run}>
            {pending ? 'Selecting…' : `Select all ${total}`}
          </Button>
        )}
        {count > 0 && (
          <div className="ml-auto flex items-center gap-2">
            <span className="text-muted-foreground text-sm" role="status">
              {count} selected
            </span>
            <Button
              variant="ghost"
              size="sm"
              disabled={pending}
              onClick={() => {
                setKept(0)
                onClear()
              }}
            >
              Clear
            </Button>
            <DeleteButton
              accessibleLabel={`Delete ${name(count)}`}
              title={`Delete ${name(count)}?`}
              description={description}
              disabledReason={pending ? 'Still selecting' : undefined}
              onDelete={async () => {
                setKept(0)
                setKept(await onDelete())
              }}
              onDeleted={() => {}}
            />
          </div>
        )}
      </div>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {kept > 0 && count > 0 && (
        <ErrorAlert>
          {name(kept)} {kept === 1 ? 'is' : 'are'} running, so {kept === 1 ? "it wasn't" : "they weren't"}{' '}
          deleted.
        </ErrorAlert>
      )}
    </>
  )
}
