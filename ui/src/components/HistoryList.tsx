import type { ReactNode } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import type { Page } from '@/api'
import { detailHref, type Section } from '@/hooks/useHashRoute'
import { usePages } from '@/hooks/usePages'
import { Pagination } from './Pagination'

const POLL_MS = 5000

interface Props<T> {
  section: Section
  title: string
  emptyText: string
  /** Must not change on each render. */
  fetchPage: (limit: number, offset: number) => Promise<Page<T>>
  renderItem: (item: T) => ReactNode
}

export function HistoryList<T extends { id: string }>({
  section,
  title,
  emptyText,
  fetchPage,
  renderItem,
}: Props<T>) {
  const { items, error, page, pages, setPage } = usePages(fetchPage, POLL_MS)

  return (
    <PageLayout title={title}>
      <div className="flex flex-col gap-3">
        {error && (
          <ErrorAlert>{error}</ErrorAlert>
        )}
        {!items && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
        {items?.length === 0 && <p className="text-muted-foreground text-sm">{emptyText}</p>}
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
      </div>
    </PageLayout>
  )
}
