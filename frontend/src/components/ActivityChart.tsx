import { Area, AreaChart, CartesianGrid, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useActivity, useAlerts } from '../api/hooks'
import type { ActivityPoint, Filters, GroupBy } from '../api/types'
import { inactivityBands } from '../libr/bands'
import { fmtDay, fmtMonth, fmtNum, fmtShortDay } from '../libr/format'
import { COLORS } from '../libr/theme'
import { EmptyState, QueryBoundary } from './QueryBoundary'

const GROUP_LABEL: Record<GroupBy, string> = { day: 'День', week: 'Тиждень', month: 'Місяць' }

const tick = (group: GroupBy) => (v: string) => (group === 'month' ? fmtMonth(v) : fmtShortDay(v))

function ActivityTooltip({ active, payload, group }: { active?: boolean; payload?: ReadonlyArray<{ payload: ActivityPoint }>; group: GroupBy }) {
  if (!active || !payload?.length) return null
  const p = payload[0].payload
  const title = group === 'month' ? fmtMonth(p.period) : group === 'week' ? `Тиждень з ${fmtDay(p.period)}` : fmtDay(p.period)
  return (
    <div className="tip">
      <div className="tip__title">{title}</div>
      <div>Коміти: <strong>{fmtNum(p.commits)}</strong></div>
      <div><span className="tone-add">+{fmtNum(p.additions)}</span> <span className="tone-del">−{fmtNum(p.deletions)}</span></div>
    </div>
  )
}

interface Props {
  repoId: number
  filters: Filters
  group: GroupBy | undefined
  onGroup: (g: GroupBy) => void
}

export function ActivityChart({ repoId, filters, group, onGroup }: Props) {
  const activity = useActivity(repoId, filters, group)
  const alerts = useAlerts(repoId, filters)
  return (
    <section className="section" aria-labelledby="activity-h">
      <div className="section__head">
        <div>
          <h2 id="activity-h">Активність у часі</h2>
          <p className="muted">Кількість комітів за період. Жовтим позначено проміжки без активності.</p>
        </div>
        <div className="segs" role="group" aria-label="Групування">
          {(Object.keys(GROUP_LABEL) as GroupBy[]).map((g) => (
            <button key={g} className={`seg ${g === group ? 'seg--on' : ''}`} onClick={() => onGroup(g)} aria-pressed={g === group}>
              {GROUP_LABEL[g]}
            </button>
          ))}
        </div>
      </div>
      <QueryBoundary query={activity} height={280}>
        {(points) => {
          if (!group || points.every((p) => p.commits === 0)) return <EmptyState title="У вибраному періоді немає комітів" />
          const bands = inactivityBands(alerts.data ?? [], points)
          return (
            <div className="chart" role="img" aria-label="Графік кількості комітів у часі">
              <ResponsiveContainer width="100%" height={280}>
                <AreaChart data={points} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="actFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={COLORS.accent} stopOpacity={0.28} />
                      <stop offset="100%" stopColor={COLORS.accent} stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid vertical={false} stroke={COLORS.line} />
                  <XAxis dataKey="period" tickFormatter={tick(group)} minTickGap={32} tickLine={false} axisLine={{ stroke: COLORS.lineStrong }} tick={{ fill: COLORS.ink3, fontSize: 12 }} />
                  <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={44} tick={{ fill: COLORS.ink3, fontSize: 12 }} />
                  {bands.map((b) => (
                    <ReferenceArea key={`${b.x1}-${b.x2}`} x1={b.x1} x2={b.x2} fill={COLORS.warn} fillOpacity={0.16} stroke="none" ifOverflow="hidden" />
                  ))}
                  <Tooltip content={<ActivityTooltip group={group} />} cursor={{ stroke: COLORS.lineStrong }} />
                  <Area type="monotone" dataKey="commits" stroke={COLORS.accent} strokeWidth={2} fill="url(#actFill)" dot={false} activeDot={{ r: 4 }} isAnimationActive={false} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )
        }}
      </QueryBoundary>
    </section>
  )
}
