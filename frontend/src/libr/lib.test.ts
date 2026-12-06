import { describe, expect, it } from 'vitest'
import type { Alert } from '../api/types'
import { autoGroup, inactivityBands } from './bands'
import { daysBetween, fmtHours, parseUtc, toISODate } from './format'
import { shiftMatrix } from './heatmap'
import { LANES, colorFor, resetColors } from './theme'

describe('parseUtc', () => {
  it('трактує наївний рядок як UTC', () => {
    expect(parseUtc('2026-12-06T13:53:34.160313').toISOString()).toBe('2026-12-06T13:53:34.160Z')
  })
  it('не додає Z вдруге', () => {
    expect(parseUtc('2026-12-06T13:53:34Z').toISOString()).toBe('2026-12-06T13:53:34.000Z')
  })
})

describe('dates', () => {
  it('toISODate не зсуває добу', () => {
    expect(toISODate(new Date(2026, 0, 5))).toBe('2026-01-05')
  })
  it('daysBetween', () => {
    expect(daysBetween('2026-01-01', '2026-01-31')).toBe(30)
  })
})

describe('fmtHours', () => {
  it('форматує різні масштаби', () => {
    expect(fmtHours(null)).toBe('—')
    expect(fmtHours(0.5)).toBe('30 хв')
    expect(fmtHours(7.2)).toBe('7 год')
    expect(fmtHours(53)).toBe('2 д 5 год')
    expect(fmtHours(48)).toBe('2 д')
  })
})

describe('shiftMatrix', () => {
  it('переносить через межу доби та тижня', () => {
    const m = Array.from({ length: 7 }, () => new Array(24).fill(0))
    m[0][23] = 3 // Пн 23:00 UTC
    m[6][23] = 2 // Нд 23:00 UTC
    const s = shiftMatrix(m, 2)
    expect(s[1][1]).toBe(3) // Вт 01:00
    expect(s[0][1]).toBe(2) // Нд -> Пн 01:00
  })
  it('зберігає загальну кількість', () => {
    const m = Array.from({ length: 7 }, (_, d) => Array.from({ length: 24 }, (_, h) => d + h))
    const total = (x: number[][]) => x.flat().reduce((a, b) => a + b, 0)
    expect(total(shiftMatrix(m, -5))).toBe(total(m))
  })
})

describe('inactivityBands', () => {
  const alert = (from: string, to: string): Alert => ({
    code: 'INACTIVITY_PERIOD', severity: 'warning', message: '', details: { from, to, days: 10 },
  })
  it('для групування за днями використовує точні дати', () => {
    const pts = ['2026-01-01', '2026-01-02', '2026-01-03', '2026-01-04'].map((period) => ({ period, commits: 0, additions: 0, deletions: 0 }))
    expect(inactivityBands([alert('2026-01-01', '2026-01-04')], pts)).toEqual([{ x1: '2026-01-01', x2: '2026-01-04', days: 10 }])
  })
  it('для тижнів бере тиждень, що містить дату', () => {
    const pts = ['2026-01-05', '2026-01-12', '2026-01-19'].map((period) => ({ period, commits: 0, additions: 0, deletions: 0 }))
    const [b] = inactivityBands([alert('2026-01-07', '2026-01-20')], pts)
    expect(b.x1).toBe('2026-01-05')
    expect(b.x2).toBe('2026-01-19')
  })
  it('ігнорує інші типи алертів', () => {
    const other: Alert = { code: 'WORKLOAD_IMBALANCE', severity: 'warning', message: '', details: {} }
    expect(inactivityBands([other], [{ period: '2026-01-01', commits: 0, additions: 0, deletions: 0 }])).toEqual([])
  })
})

describe('autoGroup', () => {
  it('обирає розумне групування', () => {
    expect(autoGroup(30)).toBe('day')
    expect(autoGroup(200)).toBe('week')
    expect(autoGroup(1000)).toBe('month')
  })
})

describe('colorFor', () => {
  it('різні учасники отримують різні кольори, а той самий — той самий', () => {
    resetColors()
    const names = ['ihor-l', 'olena-k', 'taras_dev', 'maria-p']
    const colors = names.map(colorFor)
    expect(new Set(colors).size).toBe(names.length)
    expect(colorFor('olena-k')).toBe(colors[1])
  })
  it('після вичерпання палітри починає по колу', () => {
    resetColors()
    for (let i = 0; i < LANES.length; i++) colorFor('u' + i)
    expect(colorFor('extra')).toBe(LANES[0])
  })
})
