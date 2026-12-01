import { Button } from '@/components/ui/button'

interface Props {
  label: string
  /** Starts from 0. */
  page: number
  pages: number
  onChange: (page: number) => void
}

export function Pagination({ label, page, pages, onChange }: Props) {
  if (pages <= 1) return null
  return (
    <nav className="flex items-center gap-3" aria-label={label}>
      <Button variant="outline" size="sm" disabled={page === 0} onClick={() => onChange(page - 1)}>
        Previous
      </Button>
      <span className="text-muted-foreground text-sm">
        Page {page + 1} of {pages}
      </span>
      <Button variant="outline" size="sm" disabled={page >= pages - 1} onClick={() => onChange(page + 1)}>
        Next
      </Button>
    </nav>
  )
}
