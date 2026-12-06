/** Зсуває матрицю [день тижня][година] на offsetHours годин (напр. UTC -> локальний час). */
export function shiftMatrix(matrix: number[][], offsetHours: number): number[][] {
  const out = Array.from({ length: 7 }, () => new Array<number>(24).fill(0))
  for (let d = 0; d < 7; d++) {
    for (let h = 0; h < 24; h++) {
      const t = (((d * 24 + h + offsetHours) % 168) + 168) % 168
      out[Math.floor(t / 24)][t % 24] += matrix[d]?.[h] ?? 0
    }
  }
  return out
}

/** Зсув локального часу відносно UTC у цілих годинах, або null, якщо зсув дробовий чи нульовий. */
export function localOffsetHours(date: Date = new Date()): number | null {
  const off = -date.getTimezoneOffset() / 60
  return Number.isInteger(off) && off !== 0 ? off : null
}
