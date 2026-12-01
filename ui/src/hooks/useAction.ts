import { useState } from 'react'
import { errorMessage } from '@/lib/errors'

/** Keeps track of whether an action, such as a request, is in progress or has failed. */
export function useAction() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run(action: () => Promise<void>) {
    setPending(true)
    setError(null)
    try {
      await action()
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setPending(false)
    }
  }

  return { pending, error, run, clearError: () => setError(null) }
}
