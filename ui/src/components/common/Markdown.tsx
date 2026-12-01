import { memo, type ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'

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
