import { Button } from '@/components/ui/button'

interface Props<T extends string> {
  label: string
  options: { value: T; label: string }[]
  value: T | null
  /** Also called when the selected option is clicked. */
  onChange: (value: T) => void
}

export function SegmentedControl<T extends string>({ label, options, value, onChange }: Props<T>) {
  return (
    <div role="group" aria-label={label} className="bg-muted flex w-fit flex-wrap gap-1 rounded-lg p-1">
      {options.map((option) => (
        <Button
          key={option.value}
          type="button"
          size="sm"
          variant={option.value === value ? 'outline' : 'ghost'}
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </Button>
      ))}
    </div>
  )
}
