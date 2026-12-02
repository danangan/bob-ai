import { useState, type FormEvent } from 'react'
import { extractGitHubSkills, extractSkills, type ExtractionResult } from '@/api'
import { ErrorAlert } from '@/components/common/ErrorAlert'
import { SegmentedControl } from '@/components/common/SegmentedControl'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAction } from '@/hooks/useAction'

type Source = 'files' | 'github'

const SOURCES: { value: Source; label: string }[] = [
  { value: 'files', label: 'Local files' },
  { value: 'github', label: 'GitHub' },
]

/** The most the API accepts. */
const MAX_FILES = 100
const MAX_FILE_CHARS = 200_000

async function readFiles(files: File[]) {
  if (files.length > MAX_FILES) throw new Error(`Choose up to ${MAX_FILES} files`)
  return Promise.all(
    files.map(async (file) => {
      // A character can't have more than 4 bytes, so this doesn't read files that are too large
      const content = file.size > MAX_FILE_CHARS * 4 ? null : await file.text()
      if (content === null || content.length > MAX_FILE_CHARS) throw new Error(`${file.name} is too large`)
      return { path: file.name, content }
    }),
  )
}

export function SkillImport({ onExtracted }: { onExtracted: (result: ExtractionResult) => void }) {
  const [source, setSource] = useState<Source>('files')
  const [files, setFiles] = useState<File[]>([])
  const [url, setUrl] = useState('')
  const { pending, error, run, clearError } = useAction()

  function submit(e: FormEvent) {
    e.preventDefault()
    run(async () => {
      onExtracted(
        source === 'files'
          ? await extractSkills(await readFiles(files))
          : await extractGitHubSkills(url.trim()),
      )
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Add skills</CardTitle>
        <CardDescription>
          The agent reads your files and suggests skills, and you review each one before it's
          saved. Only the text is used, not any scripts or other files it mentions.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form className="grid gap-5" onSubmit={submit}>
          {!pending && (
            <SegmentedControl
              label="Source"
              options={SOURCES}
              value={source}
              onChange={(value) => {
                setSource(value)
                clearError()
              }}
            />
          )}
          {source === 'files' ? (
            <div className="grid gap-2">
              <Label htmlFor="skill-files">Files</Label>
              <Input
                key="files"
                id="skill-files"
                type="file"
                accept=".md,.mdc,.markdown,.txt"
                multiple
                className="file:bg-secondary file:text-secondary-foreground h-auto py-1.5 file:mr-3 file:h-7 file:rounded-md file:px-3 file:text-sm file:font-medium"
                disabled={pending}
                onChange={(e) => setFiles([...(e.target.files ?? [])])}
                required
              />
            </div>
          ) : (
            <div className="grid gap-2">
              <Label htmlFor="skill-url">Public repository, folder or file</Label>
              <Input
                key="url"
                id="skill-url"
                type="url"
                value={url}
                placeholder="https://github.com/owner/repo/tree/main/skills"
                maxLength={1000}
                disabled={pending}
                onChange={(e) => setUrl(e.target.value)}
                required
              />
              <p className="text-muted-foreground text-sm">
                This uses its SKILL.md files. If there aren't any, it uses all of its Markdown and text
                files. Only add skills from people you trust.
              </p>
            </div>
          )}
          {error && <ErrorAlert className="break-words">{error}</ErrorAlert>}
          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" disabled={pending}>
              {pending ? 'Finding skills…' : 'Find skills'}
            </Button>
            <span className="text-muted-foreground text-sm" role="status">
              {pending && 'This can take a few minutes. Keep this page open.'}
            </span>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
