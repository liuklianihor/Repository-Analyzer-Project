import { useAlerts } from '../api/hooks'
import type { Filters } from '../api/types'
import { QueryBoundary } from './QueryBoundary'

export function AlertsPanel({ repoId, filters }: { repoId: number; filters: Filters }) {
  const alerts = useAlerts(repoId, filters)
  return (
    <section className="section" aria-labelledby="alerts-h">
      <h2 id="alerts-h">Що варто перевірити</h2>
      <QueryBoundary query={alerts} height={80}>
        {(list) =>
          list.length === 0 ? (
            <p className="muted">У вибраному періоді спадів активності та перекосів у навантаженні не виявлено.</p>
          ) : (
            <ul className="alerts">
              {list.map((a, i) => (
                <li key={i} className={`alert alert--${a.severity}`}>
                  <span className="alert__bar" aria-hidden="true" />
                  <span>
                    <span className="sr-only">{a.severity === 'critical' ? 'Критично: ' : a.severity === 'warning' ? 'Увага: ' : ''}</span>
                    {a.message}
                  </span>
                </li>
              ))}
            </ul>
          )
        }
      </QueryBoundary>
    </section>
  )
}
