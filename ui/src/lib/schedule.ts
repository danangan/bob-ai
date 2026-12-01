export type Frequency = 'hourly' | 'daily' | 'weekly' | 'monthly'

export interface Schedule {
  frequency: Frequency
  /** Only for hourly. */
  minute: number
  /** HH:MM. Not for hourly. */
  time: string
  /** Cron weekdays, from 0 for Sunday. Only for weekly. */
  weekdays: number[]
  /** 1 to 28, or L for the last day. Only for monthly. */
  monthDay: string
}

export const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']

export const LAST_DAY = 'L'

const pad = (value: number | string) => String(value).padStart(2, '0')

export function toCron({ frequency, minute, time, weekdays, monthDay }: Schedule): string {
  if (frequency === 'hourly') return `${minute} * * * *`
  const [hours, minutes] = time.split(':').map(Number)
  switch (frequency) {
    case 'daily':
      return `${minutes} ${hours} * * *`
    case 'weekly':
      return `${minutes} ${hours} * * ${[...weekdays].sort().join(',')}`
    case 'monthly':
      return `${minutes} ${hours} ${monthDay} * *`
  }
}

/** Returns schedules the form can't create, such as ones from the API, as cron. */
export function describeCron(cron: string): string {
  const match = cron.match(/^(\d+) (\*|\d+) (\*|\d+|L) \* (\*|[0-6](?:,[0-6])*)$/)
  if (!match) return cron
  const [, minute, hour, monthDay, weekdays] = match
  if (hour === '*') {
    return monthDay === '*' && weekdays === '*' ? `Every hour at :${pad(minute)}` : cron
  }
  const time = `${pad(hour)}:${pad(minute)}`
  if (monthDay === '*' && weekdays === '*') return `Every day at ${time}`
  if (monthDay === '*') {
    // Starts on Monday, like the form
    const names = weekdays
      .split(',')
      .map(Number)
      .sort((a, b) => ((a + 6) % 7) - ((b + 6) % 7))
      .map((day) => WEEKDAYS[day])
    return `Every ${names.join(', ')} at ${time}`
  }
  if (weekdays !== '*') return cron
  const day = monthDay === LAST_DAY ? 'the last day' : `day ${monthDay}`
  return `Every month on ${day} at ${time}`
}
