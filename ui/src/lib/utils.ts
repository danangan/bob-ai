export { cn } from "cn"

/** P2.1: one display title everywhere. Title, then a short instruction, then a fallback.
 *  The repository stays secondary text. */
export function taskTitle(task: { title: string | null; instruction: string }): string {
  if (task.title) return task.title
  const firstLine = task.instruction.split("\n")[0].trim()
  if (firstLine) return firstLine.length > 60 ? `${firstLine.slice(0, 57)}…` : firstLine
  return "Untitled task"
}
