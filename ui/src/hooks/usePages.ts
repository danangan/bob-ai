import { useCallback, useEffect, useState } from 'react'
import type { Page } from '@/api'
import { usePolling } from './usePolling'

const PAGE_SIZE = 10

/** `fetchPage` must not change on each render. Pages start from 0. */
export function usePages<T>(
  fetchPage: (limit: number, offset: number) => Promise<Page<T>>,
  intervalMs: number | null,
) {
  const [page, setPage] = useState(0)
  const fetcher = useCallback(
    async () => ({ page, ...(await fetchPage(PAGE_SIZE, page * PAGE_SIZE)) }),
    [fetchPage, page],
  )
  const { data, error, refresh } = usePolling(fetcher, intervalMs)

  useEffect(() => {
    refresh()
  }, [page, refresh])

  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE))
  // Otherwise, the new page is still loading
  const loaded = data?.page === page

  // Its last items were deleted
  const lastPage = pages - 1
  useEffect(() => {
    if (loaded && page > lastPage) setPage(lastPage)
  }, [loaded, page, lastPage])

  return {
    items: loaded ? data.items : null,
    total: data?.total ?? 0,
    error,
    page,
    pages,
    setPage,
    refresh,
  }
}
