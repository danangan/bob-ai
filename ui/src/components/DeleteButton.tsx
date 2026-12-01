import { Trash2 } from 'lucide-react'
import { ConfirmButton } from './ConfirmButton'

interface Props {
  accessibleLabel?: string
  title: string
  description: string
  disabledReason?: string
  onDelete: () => Promise<void>
  onDeleted: () => void
}

export function DeleteButton({ onDelete, onDeleted, ...props }: Props) {
  return (
    <ConfirmButton
      {...props}
      Icon={Trash2}
      label="Delete"
      confirmLabel="Delete"
      pendingLabel="Deleting…"
      dismissLabel="Cancel"
      variant="destructive"
      onConfirm={async () => {
        await onDelete()
        onDeleted()
      }}
    />
  )
}
