import { request } from './client'

/** A skill that hasn't been saved. */
export interface SkillDraft {
  name: string
  description: string
  /** Markdown. */
  content: string
  /** The file or URL it's from. */
  source: string
}

export interface Skill extends SkillDraft {
  enabled: boolean
  updated_at: string
}

export interface SourceFile {
  path: string
  content: string
}

export interface ExtractionResult {
  skills: SkillDraft[]
  /** Files that couldn't be used, and why. */
  problems: string[]
}

const skillPath = (name: string) => `/skills/${encodeURIComponent(name)}`

export const listSkills = () => request<Skill[]>('/skills')

/** These can take minutes, and don't save the skills. */
export const extractSkills = (files: SourceFile[]) =>
  request<ExtractionResult>('/skills/extract', { method: 'POST', body: JSON.stringify({ files }) })

export const extractGitHubSkills = (url: string) =>
  request<ExtractionResult>('/skills/extract-github', {
    method: 'POST',
    body: JSON.stringify({ url }),
  })

export const saveSkill = ({ name, ...skill }: SkillDraft) =>
  request<void>(skillPath(name), { method: 'PUT', body: JSON.stringify(skill) })

export const setSkillEnabled = (name: string, enabled: boolean) =>
  request<void>(`${skillPath(name)}/status`, { method: 'PUT', body: JSON.stringify({ enabled }) })

export const deleteSkill = (name: string) => request<void>(skillPath(name), { method: 'DELETE' })
