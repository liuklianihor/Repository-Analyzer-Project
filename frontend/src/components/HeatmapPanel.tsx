import { useMemo, useState } from 'react'
import { useHeatmap } from '../api/hooks'
import type { Filters } from '../api/types'
import { shiftMatrix, localOffsetHours } from '../libr/heatmap'
import { fmtNum } from '../libr/format'
import { EmptyState, QueryBoundary } from './QueryBoundary'

const DAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Нд']
const pad = (h: number) => String(h).padStart(2, '0')

function Grid({ matrix, max }: { matrix: number[][]; max: number }) {
  return (
    <div className="heat" role="img" aria-label="Теплова карта активності за днями тижня та годинами доби">
      <div className="heat__hours" aria-hidden="true">
        <span />
        {Array.from({ length: 24 }, (_, h) => <span key={h}>{h % 3 === 0 ? pad(h) : ''}</span>)}
      </div>
      {matrix.map((row, d) => (
        <div className="heat__row" key={d}>
          <span className="heat__day" aria-hidden="true">{DAYS[d]}</span>
          {row.map((v, h) => {
            const t = v > 0 ? 14 + 86 * Math.sqrt(v / max) : 0
            return (
              <span
                key={h}
                className="heat__cell"
                title={`${DAYS[d]}, ${pad(h)}:00 — ${v} ${v === 1 ? 'коміт' : 'комітів'}`}
                style={v > 0 ? { background: `color-mix(in srgb, #2F5BEA ${t}%, #EAEFF6)` } : undefined}
              />
            )
          })}
        </div>
      ))}
    </div>
  )
}

export function HeatmapPanel({ repoId, filters }: { repoId: number; filters: Filters }) {
  const heat = useHeatmap(repoId, filters)
  const offset = useMemo(() => localOffsetHours(), [])
  const [tz, setTz] = useState<'local' | 'utc'>(offset !== null ? 'local' : 'utc')

  return (
    <section className="section" aria-labelledby="heat-h">
      <div className="section__head">
        <div>
          <h2 id="heat-h">Коли працює команда</h2>
          <p className="muted">Коміти за днями тижня та годинами доби. Чим темніша клітинка, тим більше комітів.</p>
        </div>
        {offset !== null && (
          <div className="segs" role="group" aria-label="Часовий пояс">
            <button className={`seg ${tz === 'local' ? 'seg--on' : ''}`} onClick={() => setTz('local')} aria-pressed={tz === 'local'}>Мій час</button>
            <button className={`seg ${tz === 'utc' ? 'seg--on' : ''}`} onClick={() => setTz('utc')} aria-pressed={tz === 'utc'}>UTC</button>
          </div>
        )}
      </div>
      <QueryBoundary query={heat} height={220}>
        {(data) => {
          if (data.total === 0) return <EmptyState title="У вибраному періоді немає комітів" />
          const matrix = tz === 'local' && offset !== null ? shiftMatrix(data.matrix, offset) : data.matrix
          const max = Math.max(...matrix.flat(), 1)
          return (
            <>
              <div className="heatwrap"><Grid matrix={matrix} max={max} /></div>
              <div className="heat__legend" aria-hidden="true">
                <span>0</span><span className="heat__ramp" /><span>{fmtNum(max)}</span>
                <span className="heat__tz">{tz === 'utc' ? 'Час за UTC' : 'Час за поточним зсувом вашого пристрою'}</span>
              </div>
            </>
          )
        }}
      </QueryBoundary>
    </section>
  )
}
