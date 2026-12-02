import { memo, useRef, type ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useCopy } from '@/hooks/useCopy'

/** P2.6: a keyboard-accessible Copy button that confirms, not hover-only. */
function CodeBlock({ children }: { children?: ReactNode }) {
  const ref = useRef<HTMLPreElement>(null)
  const { copied, error, copy } = useCopy()
  return (
    <div className="relative">
      <pre ref={ref} tabIndex={0}>{children}</pre>
      <button
        type="button"
        aria-label={copied ? 'Copied' : 'Copy code'}
        onClick={() => copy(ref.current?.textContent ?? '')}
        title={error ? `Couldn't copy: ${error}` : undefined}
        className="bg-card text-muted-foreground hover:text-foreground absolute top-2 right-2 rounded-md border px-2 py-1 text-xs"
      >
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  )
}

function Link({ href, children }: { href?: string; children?: ReactNode }) {
  // Others can't be opened, and #links would change the app's route
  if (!href || !/^(https?:\/\/|mailto:)/i.test(href)) return <>{children}</>
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  )
}

const components: Components = {
  pre: ({ children }) => <CodeBlock>{children}</CodeBlock>,
  a: ({ href, children }) => <Link href={href}>{children}</Link>,
  // Loading a remote image could leak data in its URL without a click
  img: ({ src, alt }) => <Link href={src}>{alt || src}</Link>,
  table: ({ children }) => (
    <div className="overflow-x-auto">
      <table>{children}</table>
    </div>
  ),
}

/** Memoized, since polling re-renders chats and tasks. */
export const Markdown = memo(function Markdown({ text }: { text: string }) {
  return (
    <div className="prose prose-sm prose-neutral dark:prose-invert prose-pre:bg-code prose-pre:text-foreground prose-pre:rounded-2xl prose-pre:p-5 [&_pre_code]:text-[13px] prose-a:text-brand prose-code:before:content-none prose-code:after:content-none [&_blockquote_p]:before:content-none [&_blockquote_p]:after:content-none max-w-none min-w-0 break-words [&>:first-child]:mt-0 [&>:last-child]:mb-0">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {text}
      </ReactMarkdown>
    </div>
  )
})
