import { useEffect, useState } from 'react'
import { useAction } from './useAction'

const COPIED_MS = 2000

/** Copies text, then shows `copied` for a moment. `error` is set if the clipboard refused. */
export function useCopy() {
  const [copied, setCopied] = useState(false)
  const { error, run } = useAction()

  useEffect(() => {
    if (!copied) return
    const timer = setTimeout(() => setCopied(false), COPIED_MS)
    return () => clearTimeout(timer)
  }, [copied])

  const copy = (text: string) =>
    run(async () => {
      await navigator.clipboard.writeText(text)
      setCopied(true)
    })

  return { copied, error, copy }
}
