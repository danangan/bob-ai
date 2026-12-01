import { useState, type FormEvent } from 'react'
import { saveSkill, type ExtractionResult, type SkillDraft } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAction } from '@/hooks/useAction'
import { errorMessage } from '@/lib/errors'
import { SkillDraftFields } from './SkillDraftFields'

interface Props {
  result: ExtractionResult
  savedNames: string[]
  /** Some may have been saved, even if others weren't. */
  onChanged: () => Promise<void>
  onClose: () => void
}

export interface ReviewedSkill extends SkillDraft {
  selected: boolean
}

export function SkillReview({ result, savedNames, onChanged, onClose }: Props) {
  const [skills, setSkills] = useState<ReviewedSkill[]>(() =>
    // Replacing a saved one has to be chosen
    result.skills.map((skill) => ({ ...skill, selected: !savedNames.includes(skill.name) })),
  )
  const { pending, error, run } = useAction()
  const selected = skills.filter((skill) => skill.selected)
  const names = selected.map((skill) => skill.name)
  const hasDuplicates = new Set(names).size !== names.length

  const change = (index: number, changes: Partial<ReviewedSkill>) =>
    setSkills((current) =>
      current.map((skill, i) => (i === index ? { ...skill, ...changes } : skill)),
    )

  function submit(e: FormEvent) {
    e.preventDefault()
    run(async () => {
      const saved = new Set<number>()
      for (const [index, skill] of skills.entries()) {
        if (!skill.selected) continue
        const { name, description, content, source } = skill
        try {
          await saveSkill({ name, description, content, source })
          saved.add(index)
        } catch (e) {
          setSkills((current) => current.filter((_, i) => !saved.has(i)))
          await onChanged()
          throw new Error(`Could not save ${name}: ${errorMessage(e)}`)
        }
      }
      await onChanged()
      onClose()
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          Review {skills.length} {skills.length === 1 ? 'skill' : 'skills'}
        </CardTitle>
        <CardDescription>
          The agent follows a skill's instructions, so read them before you save it. Compare them with
          the source, since the LLM can make mistakes.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form className="grid gap-5" onSubmit={submit}>
          {skills.length === 0 && <p className="text-sm">The LLM didn't find any skills.</p>}
          {result.problems.length > 0 && (
            <ErrorAlert>
              <p>These files weren't used:</p>
              <ul className="list-disc pl-5 break-all">
                {result.problems.map((problem) => (
                  <li key={problem}>{problem}</li>
                ))}
              </ul>
            </ErrorAlert>
          )}
          {skills.map((skill, i) => (
            <SkillDraftFields
              key={i}
              id={`skill-${i}`}
              skill={skill}
              replaces={savedNames.includes(skill.name)}
              onChange={(changes) => change(i, changes)}
            />
          ))}
          {hasDuplicates && <ErrorAlert>Each skill needs its own name.</ErrorAlert>}
          {error && <ErrorAlert>{error}</ErrorAlert>}
          <div className="flex flex-wrap gap-3">
            {skills.length > 0 && (
              <Button type="submit" disabled={pending || selected.length === 0 || hasDuplicates}>
                {pending
                  ? 'Saving…'
                  : `Save ${selected.length} ${selected.length === 1 ? 'skill' : 'skills'}`}
              </Button>
            )}
            <Button type="button" variant="outline" disabled={pending} onClick={onClose}>
              {skills.length > 0 ? 'Discard' : 'Back'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
