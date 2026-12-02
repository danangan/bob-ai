import type { ModelList } from '@/api'

const PROBLEMS: Record<NonNullable<ModelList['problem']>, string> = {
  unreachable: "Can't reach the LLM provider. Please check your settings.",
  not_configured: 'Set up an LLM provider in Settings to choose a model.',
}

/** Why no model can be used, if the LLM server can't be reached or isn't set up. */
export function modelProblem(models: ModelList | null | undefined): string | null {
  return models?.problem ? PROBLEMS[models.problem] : null
}
