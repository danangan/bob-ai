import { relativeTime } from '@/lib/time'

/** Relative, with the exact date and time on hover and for screen readers. */
export function RelativeTime({ value }: { value: string }) {
  const exact = new Date(value).toLocaleString()
  return (
    <time dateTime={value} title={exact} aria-label={exact}>
      {relativeTime(value)}
    </time>
  )
}
