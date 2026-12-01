import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import type { ReviewedSkill } from './SkillReview'

interface Props {
  id: string
  skill: ReviewedSkill
  /** Whether there's a saved skill with this name. */
  replaces: boolean
  onChange: (changes: Partial<ReviewedSkill>) => void
}

export function SkillDraftFields({ id, skill, replaces, onChange }: Props) {
  return (
    <fieldset className="grid min-w-0 gap-4 rounded-xl border p-4" aria-label={skill.name}>
      <Label className="cursor-pointer break-all">
        <Checkbox
          aria-label={`Save ${skill.name}`}
          checked={skill.selected}
          onChange={(e) => onChange({ selected: e.target.checked })}
        />
        {skill.name}
      </Label>
      {replaces && (
        <p className="text-destructive text-sm" role="status">
          Saving this replaces the skill with the same name.
        </p>
      )}
      <p className="text-muted-foreground text-xs break-all">From {skill.source}</p>
      {/* Invalid values only matter if it's saved */}
      {skill.selected && (
        <>
          <div className="grid gap-2">
            <Label htmlFor={`${id}-name`}>Name</Label>
            <Input
              id={`${id}-name`}
              value={skill.name}
              onChange={(e) => onChange({ name: e.target.value })}
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              title="Use lowercase letters, numbers and single hyphens"
              maxLength={64}
              className="font-mono"
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor={`${id}-description`}>Description</Label>
            <Textarea
              id={`${id}-description`}
              value={skill.description}
              onChange={(e) => onChange({ description: e.target.value })}
              maxLength={500}
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor={`${id}-content`}>Instructions</Label>
            <Textarea
              id={`${id}-content`}
              value={skill.content}
              onChange={(e) => onChange({ content: e.target.value })}
              maxLength={100_000}
              className="max-h-96 font-mono"
              required
            />
          </div>
        </>
      )}
    </fieldset>
  )
}
