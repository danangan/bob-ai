import type { LucideIcon } from 'lucide-react'
import { useState, type MouseEvent } from 'react'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'

interface Props {
  Icon: LucideIcon
  label: string
  /** For screen readers, if the label isn't clear enough on its own. */
  accessibleLabel?: string
  title: string
  description: string
  confirmLabel: string
  pendingLabel: string
  dismissLabel: string
  variant: 'destructive' | 'outline'
  disabledReason?: string
  onConfirm: () => Promise<void>
}

/** Asks for confirmation first. The dialog stays open until onConfirm finishes. */
export function ConfirmButton({
  Icon,
  label,
  accessibleLabel,
  title,
  description,
  confirmLabel,
  pendingLabel,
  dismissLabel,
  variant,
  disabledReason,
  onConfirm,
}: Props) {
  const [open, setOpen] = useState(false)
  const { pending, error, run, clearError } = useAction()

  function changeOpen(open: boolean) {
    // Otherwise, Escape would hide whether it failed
    if (pending) return
    setOpen(open)
    clearError()
  }

  async function confirm(e: MouseEvent) {
    // Keep the dialog open until the request finishes
    e.preventDefault()
    await run(async () => {
      await onConfirm()
      setOpen(false)
    })
  }

  return (
    <AlertDialog open={open} onOpenChange={changeOpen}>
      <span title={disabledReason}>
        <AlertDialogTrigger asChild>
          <Button
            variant={variant}
            size="sm"
            aria-label={accessibleLabel}
            disabled={disabledReason !== undefined}
          >
            <Icon /> {label}
          </Button>
        </AlertDialogTrigger>
      </span>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        {error && (
          <ErrorAlert>{error}</ErrorAlert>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={pending}>{dismissLabel}</AlertDialogCancel>
          <AlertDialogAction variant="destructive" disabled={pending} onClick={confirm}>
            {pending ? pendingLabel : confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
