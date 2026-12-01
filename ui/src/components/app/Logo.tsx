import { cn } from '@/lib/utils'

/** The same symbol as the app's icon. */
export function Logo({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        'from-brand-from to-brand-to grid size-9 shrink-0 place-items-center rounded-xl bg-linear-to-b text-black',
        className,
      )}
      aria-hidden
    >
      <svg viewBox="262 304 516 416" className="w-3/5" fill="none" stroke="currentColor" strokeWidth="72" strokeLinecap="round" strokeLinejoin="round">
        <path d="M330 372l150 140-150 140M540 652h170" />
      </svg>
    </span>
  )
}
