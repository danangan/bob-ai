// Leaves out punctuation after the URL, such as **bold** or a full stop
const URL_RE = /(https?:\/\/[^\s)]*[^\s).,:;!?*_~'"`])/g

export function Linkify({ text }: { text: string }) {
  return text.split(URL_RE).map((part, i) =>
    i % 2 ? (
      <a key={i} href={part} target="_blank" rel="noreferrer" className="text-primary underline underline-offset-4">
        {part}
      </a>
    ) : (
      part
    ),
  )
}
