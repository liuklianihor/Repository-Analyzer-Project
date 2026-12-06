import { usePullRequestStats } from '../api/hooks'
import type { Filters, PullRequestStats } from '../api/types'
import { fmtHours, fmtNum } from '../libr/format'
import { colorFor } from '../libr/theme'
import { EmptyState, QueryBoundary } from './QueryBoundary'

function Inner({ s }: { s: PullRequestStats }) {
  if (s.total === 0) return <EmptyState title="У вибраному періоді немає Pull Request" />
  const pct = (n: number) => `${(n / s.total) * 100}%`
  return (
    <>
      <div className="prbar" role="img" aria-label={`Злито ${s.merged}, відкрито ${s.open}, закрито без злиття ${s.closed_unmerged}`}>
        <span className="prbar__merged" style={{ width: pct(s.merged) }} />
        <span className="prbar__open" style={{ width: pct(s.open) }} />
        <span className="prbar__closed" style={{ width: pct(s.closed_unmerged) }} />
      </div>
      <dl className="facts">
        <div><dt><i className="sw sw--merged" />Злито</dt><dd>{fmtNum(s.merged)} <small>({s.merge_rate.toFixed(0)}% від {fmtNum(s.total)})</small></dd></div>
        <div><dt><i className="sw sw--open" />Відкрито</dt><dd>{fmtNum(s.open)}</dd></div>
        <div><dt><i className="sw sw--closed" />Закрито без злиття</dt><dd>{fmtNum(s.closed_unmerged)}</dd></div>
        <div><dt>Середній час до злиття</dt><dd>{fmtHours(s.avg_hours_to_merge)}</dd></div>
        <div><dt>Медіана часу до злиття</dt><dd>{fmtHours(s.median_hours_to_merge)}</dd></div>
      </dl>
      {s.stale_open.length > 0 && (
        <>
          <h3>Давно очікують рев’ю</h3>
          <ul className="stale">
            {s.stale_open.map((p) => (
              <li key={p.number}>
                <span className="mono">#{p.number}</span>
                <span className="stale__title" title={p.title}>{p.title}</span>
                <span className="stale__who"><i className="dot" style={{ background: colorFor(p.author) }} />{p.author}</span>
                <span className="stale__age">{Math.round(p.age_days)} дн.</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}

export function PullRequestsPanel({ repoId, filters }: { repoId: number; filters: Filters }) {
  const stats = usePullRequestStats(repoId, filters)
  return (
    <section className="section" aria-labelledby="pr-h">
      <h2 id="pr-h">Pull Request</h2>
      <QueryBoundary query={stats} height={140}>{(s) => <Inner s={s} />}</QueryBoundary>
    </section>
  )
}
