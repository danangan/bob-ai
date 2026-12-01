import * as React from "react"
import { cn } from "cn"

function Checkbox({
  className,
  indeterminate = false,
  ...props
}: Omit<React.ComponentProps<"input">, "type" | "ref"> & {
  indeterminate?: boolean
}) {
  return (
    <input
      type="checkbox"
      data-slot="checkbox"
      // It can't be set in HTML
      ref={(input) => {
        if (input) input.indeterminate = indeterminate
      }}
      className={cn(
        "block size-4 cursor-pointer accent-primary disabled:cursor-not-allowed disabled:opacity-50",
        className
      )}
      {...props}
    />
  )
}

export { Checkbox }
