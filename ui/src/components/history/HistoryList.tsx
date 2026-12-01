import { Search } from 'lucide-react'
import { useMemo, useState } from 'react'
import type { Filters } from '@/api'
import { PageLayout } from '@/components/page/PageLayout'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { useDebounced } from '@/hooks/useDebounced'
import { HistoryResults, type ResultsProps } from './HistoryResults'

const SEARCH_DELAY_MS = 250
/** The most the API accepts. */
const MAX_SEARCH_CHARS = 200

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
        <HistoryResults key={JSON.stringify(filters)} {...props} filters={filters} />
      </div>
    </PageLayout>
  )
}
