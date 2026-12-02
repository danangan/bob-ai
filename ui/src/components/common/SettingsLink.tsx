import { settingsPageHref } from '@/hooks/useHashRoute'

/** An inline link to General settings, for prompts like "Connect GitHub…". */
export function SettingsLink() {
  return (
    <a href={settingsPageHref('general')} className="text-foreground underline underline-offset-2">
      Open settings
    </a>
  )
}
