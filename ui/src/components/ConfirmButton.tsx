import type { LucideIcon } from 'lucide-react'
import { useState, type MouseEvent } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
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

interface Props {
  Icon: LucideIcon
  label: string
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
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function changeOpen(open: boolean) {
    setOpen(open)
    setError(null)
  }

  async function confirm(e: MouseEvent) {
    // Keep the dialog open until the request finishes
    e.preventDefault()
    setPending(true)
    setError(null)
    try {
      await onConfirm()
      setOpen(false)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setPending(false)
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={changeOpen}>
      <span title={disabledReason}>
        <AlertDialogTrigger asChild>
          <Button variant={variant} size="sm" disabled={disabledReason !== undefined}>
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
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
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
