import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'

interface Props {
  label: string
  value: string
  maxLength?: number
  onChange: (value: string) => void
}

export function SearchInput({ label, value, maxLength, onChange }: Props) {
  return (
    <div className="relative min-w-48 flex-1">
      <Search
        aria-hidden
        className="text-muted-foreground pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2"
      />
      <Input
        type="search"
        aria-label={label}
        placeholder={label}
        value={value}
        maxLength={maxLength}
        onChange={(e) => onChange(e.target.value)}
        className="pl-9"
      />
    </div>
  )
}
