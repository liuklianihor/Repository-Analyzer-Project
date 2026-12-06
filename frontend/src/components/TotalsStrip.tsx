import type { Totals } from '../api/types'
import { fmtNum } from '../libr/format'

export function TotalsStrip({ totals }: { totals: Totals }) {
  const items: { label: string; value: string; tone?: 'add' | 'del' }[] = [
    { label: 'Коміти', value: fmtNum(totals.commits) },
    { label: 'Додано рядків', value: '+' + fmtNum(totals.additions), tone: 'add' },
    { label: 'Видалено рядків', value: '−' + fmtNum(totals.deletions), tone: 'del' },
    { label: 'Учасники', value: fmtNum(totals.contributors) },
    { label: 'Активні дні', value: fmtNum(totals.active_days) },
  ]
  return (
    <dl className="totals">
      {items.map((i) => (
        <div key={i.label} className="totals__item">
          <dd className={i.tone ? `tone-${i.tone}` : ''}>{i.value}</dd>
          <dt>{i.label}</dt>
        </div>
      ))}
    </dl>
  )
}
