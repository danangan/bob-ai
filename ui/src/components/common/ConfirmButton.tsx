import type { LucideIcon } from 'lucide-react'
import { useState, type MouseEvent, type ReactNode } from 'react'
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

export interface ConfirmDialogProps {
  title: string
  description: string
  confirmLabel: string
  pendingLabel: string
  dismissLabel: string
  onConfirm: () => Promise<void>
}

interface DialogProps extends ConfirmDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  trigger?: ReactNode
}

/** The dialog stays open until onConfirm finishes. */
export function ConfirmDialog({
  title,
  description,
  confirmLabel,
  pendingLabel,
  dismissLabel,
  onConfirm,
  open,
  onOpenChange,
  trigger,
}: DialogProps) {
  const { pending, error, run, clearError } = useAction()

  function changeOpen(open: boolean) {
    // Otherwise, Escape would hide whether it failed
    if (pending) return
    onOpenChange(open)
    clearError()
  }

  async function confirm(e: MouseEvent) {
    // Keep the dialog open until the request finishes
    e.preventDefault()
    await run(async () => {
      await onConfirm()
      onOpenChange(false)
    })
  }

  return (
    <AlertDialog open={open} onOpenChange={changeOpen}>
      {trigger}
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

interface Props extends ConfirmDialogProps {
  Icon: LucideIcon
  label: string
  /** For screen readers, if the label isn't clear enough on its own. */
  accessibleLabel?: string
  variant: 'destructive' | 'outline'
  disabledReason?: string
}

/** Asks for confirmation first. */
export function ConfirmButton({ Icon, label, accessibleLabel, variant, disabledReason, ...props }: Props) {
  const [open, setOpen] = useState(false)

  return (
    <ConfirmDialog
      {...props}
      open={open}
      onOpenChange={setOpen}
      trigger={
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
      }
    />
  )
}
