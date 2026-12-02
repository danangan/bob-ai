import { useId } from 'react'
import { cn } from '@/lib/utils'

const WEFT_CUTS = [
  [122, 126],
  [122, 326],
  [222, 226],
  [322, 126],
  [322, 326],
]
const WARP_CUTS = [
  [126, 222],
  [226, 122],
  [226, 322],
  [326, 222],
]

/** The loom.code weave: three warp and three weft threads crossing over and under. */
export function LogoMark({ className }: { className?: string }) {
  // Unique per instance, since masks are looked up by ID across the whole page
  const id = useId()
  const weft = `${id}-weft`
  const warp = `${id}-warp`
  return (
    <svg viewBox="18 18 476 476" className={cn('size-8 shrink-0', className)} aria-hidden>
      <defs>
        <mask id={weft} maskUnits="userSpaceOnUse" x="0" y="0" width="512" height="512">
          <rect width="512" height="512" fill="#fff" />
          {WEFT_CUTS.map(([x, y]) => (
            <rect key={`${x}-${y}`} x={x} y={y} width="68" height="60" fill="#000" />
          ))}
        </mask>
        <mask id={warp} maskUnits="userSpaceOnUse" x="0" y="0" width="512" height="512">
          <rect width="512" height="512" fill="#fff" />
          {WARP_CUTS.map(([x, y]) => (
            <rect key={`${x}-${y}`} x={x} y={y} width="60" height="68" fill="#000" />
          ))}
        </mask>
      </defs>
      <g fill="#F25F4C" transform="rotate(45 256 256)">
        <g mask={`url(#${weft})`}>
          {[130, 230, 330].map((y) => (
            <rect key={y} x="90" y={y} width="332" height="52" rx="26" />
          ))}
        </g>
        <g mask={`url(#${warp})`}>
          {[130, 230, 330].map((x) => (
            <rect key={x} x={x} y="90" width="52" height="332" rx="26" />
          ))}
        </g>
      </g>
    </svg>
  )
}

/** The mark and the "loom.code" wordmark. */
export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('flex items-center gap-2.5', className)}>
      <LogoMark />
      <span className="font-heading text-base font-bold tracking-tight">
        loom<span className="text-muted-foreground font-medium">.code</span>
      </span>
    </span>
  )
}
