// Дзеркало CSS-токенів: потрібне там, де кольори передаються в SVG-атрибути (Recharts).
export const COLORS = {
  ink: '#13202B',
  ink2: '#4A5967',
  ink3: '#6F7C89',
  line: '#E3E7EB',
  lineStrong: '#C3CBD3',
  accent: '#2F5BEA',
  add: '#1A7F4B',
  del: '#C0362C',
  warn: '#C98A1B',
  merged: '#8250DF',
}

// «Доріжки» як у git-графі: кожен учасник має свій стабільний колір.
export const LANES = ['#2F5BEA', '#E8590C', '#1A9E6B', '#9B51E0', '#D6336C', '#0C8599', '#B08900', '#6F7C89']

const assigned = new Map<string, number>()

/**
 * Стабільний колір учасника в межах сесії. Кольори роздаються по черзі, тож у команді до 8 осіб
 * жодні два учасники не отримають однаковий (хеш давав колізії).
 */
export function colorFor(login: string): string {
  let lane = assigned.get(login)
  if (lane === undefined) {
    lane = assigned.size % LANES.length
    assigned.set(login, lane)
  }
  return LANES[lane]
}

/** Лише для тестів. */
export function resetColors(): void {
  assigned.clear()
}
