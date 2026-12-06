const numberFmt = new Intl.NumberFormat('uk-UA')
export const fmtNum = (n: number) => numberFmt.format(n)

export function parseUtc(s: string): Date {
  return new Date(/(Z|[+-]\d{2}:?\d{2})$/i.test(s) ? s : s + 'Z')
}

/** 'YYYY-MM-DD' -> Date у локальному часі (без зсуву доби). */
export function parseDay(s: string): Date {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function toISODate(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export const fmtDay = (s: string) =>
  parseDay(s).toLocaleDateString('uk-UA', { day: 'numeric', month: 'short', year: 'numeric' })

export const fmtShortDay = (s: string) => parseDay(s).toLocaleDateString('uk-UA', { day: 'numeric', month: 'short' })

export const fmtMonth = (s: string) => parseDay(s).toLocaleDateString('uk-UA', { month: 'short', year: 'numeric' })

export const fmtDateTime = (utc: string) =>
  parseUtc(utc).toLocaleString('uk-UA', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })

export const fmtTime = (utc: string) => parseUtc(utc).toLocaleTimeString('uk-UA', { hour: '2-digit', minute: '2-digit' })

export function fmtRelative(utc: string, now: number = Date.now()): string {
  const diffSec = Math.round((parseUtc(utc).getTime() - now) / 1000)
  const rtf = new Intl.RelativeTimeFormat('uk', { numeric: 'auto' })
  const abs = Math.abs(diffSec)
  if (abs < 45) return 'щойно'
  if (abs < 3600) return rtf.format(Math.round(diffSec / 60), 'minute')
  if (abs < 86400) return rtf.format(Math.round(diffSec / 3600), 'hour')
  if (abs < 86400 * 30) return rtf.format(Math.round(diffSec / 86400), 'day')
  return rtf.format(Math.round(diffSec / (86400 * 30)), 'month')
}

/** Тривалість у годинах -> «45 хв», «7 год», «2 д 5 год». */
export function fmtHours(hours: number | null): string {
  if (hours === null) return '—'
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))} хв`
  if (hours < 48) return `${Math.round(hours)} год`
  const days = Math.floor(hours / 24)
  const rest = Math.round(hours - days * 24)
  return rest ? `${days} д ${rest} год` : `${days} д`
}

export const firstLine = (s: string) => s.split('\n', 1)[0]

export function daysBetween(from: string, to: string): number {
  return Math.round((parseDay(to).getTime() - parseDay(from).getTime()) / 86400000)
}
