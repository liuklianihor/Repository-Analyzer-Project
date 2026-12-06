import { useFilterOptions } from '../api/hooks'
import type { Filters } from '../api/types'
import { toISODate } from '../libr/format'

interface Props {
  repoId: number
  filters: Filters
  active: boolean
  onChange: (patch: Record<string, string | undefined>) => void
  onReset: () => void
}

const PRESETS = [
  { label: '30 днів', days: 30 },
  { label: '90 днів', days: 90 },
]

function daysAgo(n: number) {
  const d = new Date()
  d.setDate(d.getDate() - n)
  return toISODate(d)
}

export function FiltersBar({ repoId, filters, active, onChange, onReset }: Props) {
  const opts = useFilterOptions(repoId)
  const today = toISODate(new Date())
  const isPreset = (days: number) => filters.from === daysAgo(days) && (!filters.to || filters.to === today)
  const allTime = !filters.from && !filters.to

  return (
    <section className="filters" aria-label="Фільтри">
      <div className="segs" role="group" aria-label="Період">
        <button className={`seg ${allTime ? 'seg--on' : ''}`} onClick={() => onChange({ from: undefined, to: undefined })} aria-pressed={allTime}>
          Увесь час
        </button>
        {PRESETS.map((p) => (
          <button key={p.days} className={`seg ${isPreset(p.days) ? 'seg--on' : ''}`} onClick={() => onChange({ from: daysAgo(p.days), to: undefined })} aria-pressed={isPreset(p.days)}>
            {p.label}
          </button>
        ))}
      </div>
      <label className="field field--inline">
        <span>З</span>
        <input type="date" value={filters.from ?? opts.data?.first_commit_date ?? ''} max={filters.to ?? today} onChange={(e) => onChange({ from: e.target.value || undefined })} />
      </label>
      <label className="field field--inline">
        <span>По</span>
        <input type="date" value={filters.to ?? today} min={filters.from} onChange={(e) => onChange({ to: e.target.value || undefined })} />
      </label>
      <label className="field field--inline">
        <span>Гілка</span>
        <select value={filters.branch ?? ''} onChange={(e) => onChange({ branch: e.target.value || undefined })}>
          <option value="">Усі гілки</option>
          {opts.data?.branches.map((b) => <option key={b}>{b}</option>)}
        </select>
      </label>
      <label className="field field--inline">
        <span>Учасник</span>
        <select value={filters.contributor ?? ''} onChange={(e) => onChange({ contributor: e.target.value || undefined })}>
          <option value="">Усі учасники</option>
          {opts.data?.contributors.map((c) => <option key={c.login} value={c.login}>{c.login}</option>)}
        </select>
      </label>
      {active && <button className="btn btn--quiet" onClick={onReset}>Скинути фільтри</button>}
    </section>
  )
}
