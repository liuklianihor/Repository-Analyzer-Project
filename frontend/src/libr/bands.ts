import type { ActivityPoint, Alert } from '../api/types'

export interface Band {
  x1: string
  x2: string
  days: number
}

/** Періоди неактивності (з алертів) -> проміжки на осі X графіка активності. */
export function inactivityBands(alerts: Alert[], points: ActivityPoint[]): Band[] {
  if (points.length === 0) return []
  // Відрізок осі, у якому лежить дата: останній період, що починається не пізніше за неї.
  const bucketOf = (date: string) => {
    let found = points[0].period
    for (const p of points) {
      if (p.period <= date) found = p.period
      else break
    }
    return found
  }
  const bands: Band[] = []
  for (const a of alerts) {
    if (a.code !== 'INACTIVITY_PERIOD') continue
    const from = String(a.details.from ?? '')
    const to = String(a.details.to ?? '')
    if (!from || !to) continue
    const x1 = bucketOf(from)
    const x2 = bucketOf(to)
    if (x1 <= x2) bands.push({ x1, x2, days: Number(a.details.days ?? 0) })
  }
  return bands
}

/** Автоматичний вибір групування за довжиною періоду. */
export function autoGroup(days: number): 'day' | 'week' | 'month' {
  if (days <= 60) return 'day'
  if (days <= 540) return 'week'
  return 'month'
}
