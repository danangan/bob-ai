import type { ReactNode } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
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
    <Card className="max-w-3xl">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {!items && !error && [0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
        {items?.length === 0 && <p className="text-muted-foreground text-sm">{emptyText}</p>}
        {items?.map((item) => (
          <a
            key={item.id}
            href={detailHref(section, item.id)}
            className="hover:bg-muted flex min-w-0 flex-col gap-1 rounded-lg border p-3"
          >
            {renderItem(item)}
          </a>
        ))}
        <Pagination label={`${title} pages`} page={page} pages={pages} onChange={setPage} />
      </CardContent>
    </Card>
  )
}
