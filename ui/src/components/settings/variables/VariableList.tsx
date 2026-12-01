import { Pencil } from 'lucide-react'
import { deleteVariable, type Variable } from '@/api'
import { DeleteButton } from '@/components/common/DeleteButton'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { variableHref } from '@/hooks/useHashRoute'
import { SAVED_SECRET } from '../savedSecret'

interface Props {
  title: string
  description: string
  emptyText: string
  variables: Variable[]
  onEdit: () => void
  onDeleted: () => void
}

export function VariableList({ title, description, emptyText, variables, onEdit, onDeleted }: Props) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        {variables.length === 0 && <p className="text-muted-foreground text-sm">{emptyText}</p>}
        <ul className="grid divide-y" aria-label={title}>
          {variables.map((variable) => (
            <li
              key={variable.name}
              aria-label={variable.name}
              className="flex flex-wrap items-center gap-3 py-3 first:pt-0 last:pb-0"
            >
              <div className="min-w-40 flex-1">
                <p className="font-mono text-sm break-all">{variable.name}</p>
                <p className="text-muted-foreground line-clamp-2 text-sm break-all">
                  {variable.value ?? SAVED_SECRET}
                </p>
              </div>
              <div className="flex gap-2">
                <Button asChild variant="outline" size="sm">
                  <a
                    href={variableHref(variable)}
                    onClick={onEdit}
                    aria-label={`${variable.secret ? 'Replace' : 'Edit'} ${variable.name}`}
                  >
                    <Pencil /> {variable.secret ? 'Replace' : 'Edit'}
                  </a>
                </Button>
                <DeleteButton
                  accessibleLabel={`Delete ${variable.name}`}
                  title={`Delete ${variable.name}?`}
                  description="This can't be undone. Anything that uses it, such as an integration, stops working until you add it again."
                  onDelete={() => deleteVariable(variable.name)}
                  onDeleted={onDeleted}
                />
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
