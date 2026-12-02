import { useState } from 'react'
import { listSkills, type ExtractionResult } from '@/api'
import { LoadError } from '@/components/common/LoadError'
import { PageLayout } from '@/components/page/PageLayout'
import { Skeleton } from '@/components/ui/skeleton'
import { usePolling } from '@/hooks/usePolling'
import { SkillCard } from './SkillCard'
import { SkillImport } from './SkillImport'
import { SkillReview } from './SkillReview'

export function Skills() {
  const { data: skills, error, refresh } = usePolling(listSkills, null)
  const [extracted, setExtracted] = useState<ExtractionResult | null>(null)

  return (
    <PageLayout
      title="Skills"
      subtitle="Instructions for certain kinds of work. The agent uses the enabled ones when they fit."
    >
      {extracted ? (
        <SkillReview
          result={extracted}
          savedNames={skills?.map((skill) => skill.name) ?? []}
          onChanged={refresh}
          onClose={() => setExtracted(null)}
        />
      ) : (
        // It has to know which names would replace a saved skill
        skills && !error && <SkillImport onExtracted={setExtracted} />
      )}
      {error && <LoadError onRetry={refresh}>{error}</LoadError>}
      {!skills && !error && <Skeleton className="h-48" />}
      {skills && (
        <section className="grid gap-3">
          <h2 className="text-muted-foreground text-sm">Saved skills</h2>
          {skills.length === 0 && (
            <p className="text-muted-foreground text-sm">
              No skills yet. Add one above to teach the agent how you like a kind of work done.
            </p>
          )}
          {skills.map((skill) => (
            <SkillCard key={skill.name} skill={skill} onChanged={refresh} />
          ))}
        </section>
      )}
    </PageLayout>
  )
}
