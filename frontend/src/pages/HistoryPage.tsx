import { Link } from 'react-router-dom'
import { useHistory, useRepositories } from '../api/hooks'
import { EmptyState, QueryBoundary } from '../components/QueryBoundary'
import { fmtDateTime, fmtDay } from '../libr/format'

export function HistoryPage() {
  const history = useHistory()
  const repos = useRepositories()
  const idByName = new Map((repos.data ?? []).map((r) => [`${r.owner}/${r.name}`, r.id]))

  return (
    <>
      <div className="pagehead">
        <div>
          <h1>Історія аналізів</h1>
          <p className="muted">Ваші останні перегляди статистики та сформовані звіти.</p>
        </div>
      </div>
      <QueryBoundary query={history} height={200}>
        {(items) =>
          items.length === 0 ? (
            <EmptyState title="Історія порожня">Відкрийте дашборд будь-якого репозиторію — аналіз збережеться тут.</EmptyState>
          ) : (
            <div className="tablewrap sheet">
              <table className="table">
                <thead>
                  <tr>
                    <th scope="col">Коли</th>
                    <th scope="col">Репозиторій</th>
                    <th scope="col">Період</th>
                    <th scope="col">Фільтри</th>
                    <th scope="col">Звіти</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((h) => {
                    const repoId = idByName.get(h.repository)
                    const qs = new URLSearchParams({ from: h.date_from, to: h.date_to })
                    if (h.branch) qs.set('branch', h.branch)
                    if (h.contributor) qs.set('contributor', h.contributor)
                    return (
                      <tr key={h.id}>
                        <td className="nowrap">{fmtDateTime(h.created_at)}</td>
                        <td>{repoId ? <Link to={`/repositories/${repoId}?${qs}`}>{h.repository}</Link> : h.repository}</td>
                        <td className="nowrap">{fmtDay(h.date_from)} — {fmtDay(h.date_to)}</td>
                        <td>{[h.branch && `гілка ${h.branch}`, h.contributor && `учасник ${h.contributor}`].filter(Boolean).join(', ') || <span className="muted">без фільтрів</span>}</td>
                        <td>{h.reports.map((r, i) => <span key={i} className="chip">{r}</span>)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )
        }
      </QueryBoundary>
    </>
  )
}
