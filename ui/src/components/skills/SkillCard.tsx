import { deleteSkill, setSkillEnabled, type Skill } from '@/api'
import { DeleteButton } from '@/components/common/DeleteButton'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Linkify } from '@/components/common/Linkify'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useAction } from '@/hooks/useAction'

interface Props {
  skill: Skill
  onChanged: () => Promise<void>
}

export function SkillCard({ skill, onChanged }: Props) {
  const { pending, error, run } = useAction()
  const action = skill.enabled ? 'Disable' : 'Enable'

  const toggle = () =>
    run(async () => {
      await setSkillEnabled(skill.name, !skill.enabled)
      await onChanged()
    })

  return (
    <article className="bg-card grid min-w-0 gap-3 rounded-2xl p-4" aria-label={skill.name}>
      <div className="flex flex-wrap items-center gap-3">
        <h3 className="font-mono text-sm font-medium break-all">{skill.name}</h3>
        <Badge variant={skill.enabled ? 'default' : 'secondary'}>
          {skill.enabled ? 'Enabled' : 'Disabled'}
        </Badge>
        <div className="ml-auto flex gap-2">
          <Button
            variant="outline"
            size="sm"
            aria-label={`${action} ${skill.name}`}
            disabled={pending}
            onClick={toggle}
          >
            {action}
          </Button>
          <DeleteButton
            accessibleLabel={`Delete ${skill.name}`}
            title={`Delete ${skill.name}?`}
            description="This can't be undone. To only stop the agent from using it, disable it instead."
            onDelete={() => deleteSkill(skill.name)}
            onDeleted={onChanged}
          />
        </div>
      </div>
      {error && <ErrorAlert>{error}</ErrorAlert>}
      <p className="text-sm break-words">{skill.description}</p>
      <p className="text-muted-foreground text-xs break-all">
        From <Linkify text={skill.source} />
      </p>
      <details>
        <summary className="text-muted-foreground cursor-pointer text-sm">Instructions</summary>
        {/* Not formatted, so that nothing is hidden */}
        <pre className="bg-code mt-2 max-h-96 overflow-auto rounded-xl p-3 text-xs break-words whitespace-pre-wrap">
          {skill.content}
        </pre>
      </details>
    </article>
  )
}
