import { useCallback, useState, type ReactNode } from 'react'
import { listAllIds, type BulkDeleteResult, type Filters, type Page } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Pagination } from '@/components/common/Pagination'
import { Checkbox } from '@/components/ui/checkbox'
import { Skeleton } from '@/components/ui/skeleton'
import { detailHref, type Section } from '@/hooks/useHashRoute'
import { usePages } from '@/hooks/usePages'
import { BulkActions } from './BulkActions'

const POLL_MS = 5000

export interface ResultsProps<T> {
  section: Section
  title: string
  emptyText: string
  /** Must not change on each render. */
  fetchPage: (limit: number, offset: number, filters: Filters) => Promise<Page<T>>
  renderItem: (item: T) => ReactNode
  getName: (item: T) => string
  deleteItems: (ids: string[]) => Promise<BulkDeleteResult>
  /** What else deleting them does. */
  deleteDescription: string
  onDeleted: () => void
}

/** Use the filters as the key. When they change, it starts from the first page and
 * clears the selection, so that items that are no longer shown can't be deleted. */
export function HistoryResults<T extends { id: string }>({
  section,
  title,
  emptyText,
  fetchPage,
  renderItem,
  getName,
  deleteItems,
  deleteDescription,
  onDeleted,
  filters,
}: ResultsProps<T> & { filters: Filters }) {
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set())
  const fetchMatches = useCallback(
    (limit: number, offset: number) => fetchPage(limit, offset, filters),
    [fetchPage, filters],
  )
  const { items, total, error, page, pages, setPage, refresh } = usePages(fetchMatches, POLL_MS)

  function select(ids: string[], checked: boolean) {
    setSelected((current) => {
      const next = new Set(current)
      ids.forEach((id) => (checked ? next.add(id) : next.delete(id)))
      return next
    })
  }

  async function deleteSelected() {
    try {
      const { kept } = await deleteItems([...selected])
      setSelected(new Set(kept))
      return kept.length
    } finally {
      // Some may have been deleted even if it failed
      await refresh()
      onDeleted()
    }
  }

  return (
    <>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {!items && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
      {items?.length === 0 && (
        <p className="text-muted-foreground text-sm" role="status">
          {Object.values(filters).some(Boolean) ? 'No matches.' : emptyText}
        </p>
      )}
      {((items && items.length > 0) || selected.size > 0) && (
        <BulkActions
          section={section}
          pageIds={items?.map((item) => item.id) ?? []}
          selected={selected}
          total={total}
          description={deleteDescription}
          onSelect={select}
          onSelectAll={async () => setSelected(new Set(await listAllIds(fetchMatches)))}
          onClear={() => setSelected(new Set())}
          onDelete={deleteSelected}
        />
      )}
      {items && items.length > 0 && (
        <ul className="grid gap-3" aria-label={title}>
          {items.map((item) => (
            <li key={item.id} className="flex min-w-0 items-center gap-1">
              {/* Not in the link, so that it doesn't open it */}
              <label className="cursor-pointer p-2">
                <Checkbox
                  aria-label={`Select ${getName(item)}`}
                  checked={selected.has(item.id)}
                  onChange={(e) => select([item.id], e.target.checked)}
                />
              </label>
              <a
                href={detailHref(section, item.id)}
                className="bg-card hover:bg-muted flex min-w-0 flex-1 flex-col gap-1.5 rounded-2xl p-4 transition-colors"
              >
                {renderItem(item)}
              </a>
            </li>
          ))}
        </ul>
      )}
      <Pagination label={`${title} pages`} page={page} pages={pages} onChange={setPage} />
    </>
  )
}
