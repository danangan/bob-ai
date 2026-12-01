import type { ReactNode } from 'react'

interface Props {
  title: string
  /** Shown at the top, on the blue background. */
  highlight?: ReactNode
  footer?: ReactNode
  children: ReactNode
}

export function SidePanel({ title, highlight, footer, children }: Props) {
  return (
    <aside className="flex shrink-0 flex-col border-t lg:w-80 lg:border-t-0 lg:border-l" aria-label={title}>
      <h2 className="flex min-h-16 shrink-0 items-center border-b px-5 text-base font-medium">{title}</h2>
      <div className="min-h-0 flex-1 lg:overflow-y-auto">
        {highlight && (
          <div className="from-brand-from to-brand-to bg-linear-to-br p-4">
            <div className="bg-card/90 rounded-xl p-3.5">{highlight}</div>
          </div>
        )}
        <div className="grid gap-6 p-5">{children}</div>
      </div>
      {footer && <div className="shrink-0 border-t p-4">{footer}</div>}
    </aside>
  )
}
