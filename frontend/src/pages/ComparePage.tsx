import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useCompare, useFilterOptions, type CompareRequest } from '../api/hooks'
import type { Comparison, ComparisonSide } from '../api/types'
import { EmptyState, ErrorState, Skeleton } from '../components/QueryBoundary'
import { fmtDay, fmtHours, fmtNum, toISODate } from '../libr/format'

type Mode = 'contributors' | 'periods'

function sideTitle(s: ComparisonSide, mode: Mode) {
  return mode === 'contributors' ? (s.contributor ?? s.label) : `${fmtDay(s.date_from)} — ${fmtDay(s.date_to)}`
}

interface Row { label: string; a: number | null; b: number | null; format: (n: number | null) => string }

function rowsOf(c: Comparison): Row[] {
  const n = (v: number | null) => (v === null ? '—' : fmtNum(v))
  return [
    { label: 'Коміти', a: c.a.totals.commits, b: c.b.totals.commits, format: n },
    { label: 'Додано рядків', a: c.a.totals.additions, b: c.b.totals.additions, format: n },
    { label: 'Видалено рядків', a: c.a.totals.deletions, b: c.b.totals.deletions, format: n },
    { label: 'Активні дні', a: c.a.totals.active_days, b: c.b.totals.active_days, format: n },
    { label: 'Pull Request створено', a: c.a.pull_requests.total, b: c.b.pull_requests.total, format: n },
    { label: 'Pull Request злито', a: c.a.pull_requests.merged, b: c.b.pull_requests.merged, format: n },
    { label: 'Середній час до злиття', a: c.a.pull_requests.avg_hours_to_merge, b: c.b.pull_requests.avg_hours_to_merge, format: (v) => fmtHours(v) },
  ]
}

function delta(r: Row): string {
  if (r.a === null || r.b === null) return '—'
  const d = r.b - r.a
  if (d === 0) return '0'
  return `${d > 0 ? '+' : '−'}${r.format(Math.abs(d))}`
}

function Result({ c }: { c: Comparison }) {
  const mode = c.mode
  const rows = rowsOf(c)
  return (
    <div className="tablewrap">
      <table className="table table--compare">
        <thead>
          <tr>
            <th scope="col">Показник</th>
            <th scope="col">{sideTitle(c.a, mode)}</th>
            <th scope="col">{sideTitle(c.b, mode)}</th>
            <th scope="col" className="num">Різниця (друге − перше)</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const max = Math.max(r.a ?? 0, r.b ?? 0, 1)
            const cell = (v: number | null, cls: string) => (
              <td>
                <span className="cmp__val">{r.format(v)}</span>
                <span className="cmp__bar"><span className={cls} style={{ width: `${((v ?? 0) / max) * 100}%` }} /></span>
              </td>
            )
            return (
              <tr key={r.label}>
                <th scope="row">{r.label}</th>
                {cell(r.a, 'cmp__a')}
                {cell(r.b, 'cmp__b')}
                <td className="num">{delta(r)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function ComparePage() {
  const id = Number(useParams().id)
  const opts = useFilterOptions(id)
  const [mode, setMode] = useState<Mode>('contributors')
  const [a, setA] = useState('')
  const [b, setB] = useState('')
  const [branch, setBranch] = useState('')
  const today = toISODate(new Date())
  const monthAgo = toISODate(new Date(Date.now() - 30 * 86400000))
  const twoMonthsAgo = toISODate(new Date(Date.now() - 60 * 86400000))
  const [period, setPeriod] = useState({ aFrom: twoMonthsAgo, aTo: monthAgo, bFrom: monthAgo, bTo: today })
  const [req, setReq] = useState<CompareRequest | null>(null)
  const result = useCompare(id, req)

  // за замовчуванням — двоє найактивніших учасників
  useEffect(() => {
    const list = opts.data?.contributors ?? []
    if (!a && list[0]) setA(list[0].login)
    if (!b && list[1]) setB(list[1].login)
  }, [opts.data, a, b])

  const submit = (e: FormEvent) => {
    e.preventDefault()
    setReq(
      mode === 'contributors'
        ? { mode, a, b, branch: branch || undefined }
        : { mode, a_from: period.aFrom, a_to: period.aTo, b_from: period.bFrom, b_to: period.bTo, branch: branch || undefined },
    )
  }
  const invalid = mode === 'contributors' ? !a || !b || a === b : !period.aFrom || !period.aTo || !period.bFrom || !period.bTo

  const setP = (k: keyof typeof period) => (e: ChangeEvent<HTMLInputElement>) => setPeriod({ ...period, [k]: e.target.value })

  if (!Number.isFinite(id)) return <ErrorState message="Некоректний ідентифікатор репозиторію." />
  return (
    <>
      <div className="pagehead">
        <div>
          <p className="crumb"><Link to={`/repositories/${id}`}>← До дашборду</Link></p>
          <h1>Порівняння</h1>
          <p className="muted">Зіставте двох учасників або два періоди, щоб побачити різницю у внеску.</p>
        </div>
      </div>

      <div className="sheet">
        <form className="compare__form" onSubmit={submit}>
          <div className="segs" role="group" aria-label="Що порівнювати">
            <button type="button" className={`seg ${mode === 'contributors' ? 'seg--on' : ''}`} onClick={() => { setMode('contributors'); setReq(null) }} aria-pressed={mode === 'contributors'}>Двох учасників</button>
            <button type="button" className={`seg ${mode === 'periods' ? 'seg--on' : ''}`} onClick={() => { setMode('periods'); setReq(null) }} aria-pressed={mode === 'periods'}>Два періоди</button>
          </div>

          {mode === 'contributors' ? (
            <div className="compare__fields">
              <label className="field"><span>Перший учасник</span>
                <select value={a} onChange={(e) => setA(e.target.value)}>
                  <option value="">Оберіть…</option>
                  {opts.data?.contributors.map((c) => <option key={c.login}>{c.login}</option>)}
                </select>
              </label>
              <label className="field"><span>Другий учасник</span>
                <select value={b} onChange={(e) => setB(e.target.value)}>
                  <option value="">Оберіть…</option>
                  {opts.data?.contributors.map((c) => <option key={c.login}>{c.login}</option>)}
                </select>
              </label>
            </div>
          ) : (
            <div className="compare__fields">
              <fieldset><legend>Перший період</legend>
                <label className="field field--inline"><span>З</span><input type="date" value={period.aFrom} onChange={setP('aFrom')} /></label>
                <label className="field field--inline"><span>По</span><input type="date" value={period.aTo} onChange={setP('aTo')} /></label>
              </fieldset>
              <fieldset><legend>Другий період</legend>
                <label className="field field--inline"><span>З</span><input type="date" value={period.bFrom} onChange={setP('bFrom')} /></label>
                <label className="field field--inline"><span>По</span><input type="date" value={period.bTo} onChange={setP('bTo')} /></label>
              </fieldset>
            </div>
          )}
          <label className="field field--narrow"><span>Гілка</span>
            <select value={branch} onChange={(e) => setBranch(e.target.value)}>
              <option value="">Усі гілки</option>
              {opts.data?.branches.map((x) => <option key={x}>{x}</option>)}
            </select>
          </label>
          {mode === 'contributors' && a && a === b && <p className="form__error">Оберіть двох різних учасників.</p>}
          <div><button className="btn btn--primary" disabled={invalid || result.isFetching}>Порівняти</button></div>
        </form>

        <section className="section">
          {!req ? (
            <EmptyState title="Оберіть, що порівняти">Результат з’явиться тут після натискання «Порівняти».</EmptyState>
          ) : result.isPending ? (
            <Skeleton height={240} />
          ) : result.isError ? (
            <ErrorState message={result.error.message} />
          ) : (
            <Result c={result.data} />
          )}
        </section>
      </div>
    </>
  )
}
