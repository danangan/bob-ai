import { Trash2 } from 'lucide-react'
import { ConfirmButton, ConfirmDialog } from './ConfirmButton'

interface DeleteProps {
  title: string
  description: string
  onDelete: () => Promise<void>
  onDeleted: () => void
}

const deleteLabels = (onDelete: () => Promise<void>, onDeleted: () => void) => ({
  confirmLabel: 'Delete',
  pendingLabel: 'Deleting…',
  dismissLabel: 'Cancel',
  onConfirm: async () => {
    await onDelete()
    onDeleted()
  },
})

interface Props extends DeleteProps {
  accessibleLabel?: string
  disabledReason?: string
}

export function DeleteButton({ onDelete, onDeleted, ...props }: Props) {
  return (
    <ConfirmButton
      {...props}
      {...deleteLabels(onDelete, onDeleted)}
      Icon={Trash2}
      label="Delete"
      variant="destructive"
    />
  )
}

interface DialogProps extends DeleteProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** For opening the confirmation from elsewhere, such as a menu. */
export function DeleteDialog({ onDelete, onDeleted, ...props }: DialogProps) {
  return <ConfirmDialog {...props} {...deleteLabels(onDelete, onDeleted)} />
}
