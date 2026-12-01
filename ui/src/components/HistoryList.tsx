import { Search } from 'lucide-react'
import { useCallback, useMemo, useState, type ReactNode } from 'react'
import type { Filters, Page } from '@/api'
import { ErrorAlert } from '@/components/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Skeleton } from '@/components/ui/skeleton'
import { useDebounced } from '@/hooks/useDebounced'
import { detailHref, type Section } from '@/hooks/useHashRoute'
import { usePages } from '@/hooks/usePages'
import { Pagination } from './Pagination'

const POLL_MS = 5000
const SEARCH_DELAY_MS = 250
/** The most the API accepts. */
const MAX_SEARCH_CHARS = 200

interface ResultsProps<T> {
  section: Section
  title: string
  emptyText: string
  /** Must not change on each render. */
  fetchPage: (limit: number, offset: number, filters: Filters) => Promise<Page<T>>
  renderItem: (item: T) => ReactNode
}

export interface FilterSelect {
  /** The query parameter. */
  name: string
  label: string
  /** The first one's value must be empty, and shows everything. */
  options: { value: string; label: string }[]
}

interface Props<T> extends ResultsProps<T> {
  searchLabel: string
  selects: FilterSelect[]
}

/** Use the filters as the key, so it starts from the first page when they change. */
function Results<T extends { id: string }>({
  section,
  title,
  emptyText,
  fetchPage,
  renderItem,
  filters,
}: ResultsProps<T> & { filters: Filters }) {
  const fetchMatches = useCallback(
    (limit: number, offset: number) => fetchPage(limit, offset, filters),
    [fetchPage, filters],
  )
  const { items, error, page, pages, setPage } = usePages(fetchMatches, POLL_MS)

  return (
    <>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      {!items && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
      {items?.length === 0 && (
        <p className="text-muted-foreground text-sm" role="status">
          {Object.values(filters).some(Boolean) ? 'No matches.' : emptyText}
        </p>
      )}
      {items?.map((item) => (
        <a
          key={item.id}
          href={detailHref(section, item.id)}
          className="bg-card hover:bg-muted flex min-w-0 flex-col gap-1.5 rounded-2xl p-4 transition-colors"
        >
          {renderItem(item)}
        </a>
      ))}
      <Pagination label={`${title} pages`} page={page} pages={pages} onChange={setPage} />
    </>
  )
}

export function HistoryList<T extends { id: string }>({
  searchLabel,
  selects,
  ...props
}: Props<T>) {
  const [text, setText] = useState('')
  const [selected, setSelected] = useState<Filters>({})
  const search = useDebounced(text.trim(), SEARCH_DELAY_MS)
  const filters = useMemo(() => ({ ...selected, search }), [selected, search])

  return (
    <PageLayout title={props.title}>
      <div className="flex flex-col gap-3">
        <div className="mb-3 flex flex-wrap gap-3" role="search">
          <div className="relative min-w-48 flex-1">
            <Search
              aria-hidden
              className="text-muted-foreground pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2"
            />
            <Input
              type="search"
              aria-label={searchLabel}
              placeholder={searchLabel}
              value={text}
              maxLength={MAX_SEARCH_CHARS}
              onChange={(e) => setText(e.target.value)}
              className="pl-9"
            />
          </div>
          {selects.map(({ name, label, options }) => (
            <NativeSelect
              key={name}
              aria-label={label}
              value={selected[name] ?? ''}
              onChange={(e) => setSelected({ ...selected, [name]: e.target.value })}
            >
              {options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </NativeSelect>
          ))}
        </div>
        <Results key={JSON.stringify(filters)} {...props} filters={filters} />
      </div>
    </PageLayout>
  )
}
