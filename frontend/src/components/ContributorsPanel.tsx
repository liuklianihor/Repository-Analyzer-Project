import { useState } from 'react'
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useContributorStats } from '../api/hooks'
import type { ContributorStat, Filters } from '../api/types'
import { fmtNum } from '../libr/format'
import { COLORS, colorFor } from '../libr/theme'
import { EmptyState, QueryBoundary } from './QueryBoundary'

type Metric = 'commits' | 'churn'
const METRIC_LABEL: Record<Metric, string> = { commits: 'Коміти', churn: 'Обсяг змін' }
const OTHERS = 'Інші'

function ValueTip({ active, payload, metric }: { active?: boolean; payload?: ReadonlyArray<{ payload: { name: string; value: number; pct: number } }>; metric: Metric }) {
  if (!active || !payload?.length) return null
  const p = payload[0].payload
  return (
    <div className="tip">
      <div className="tip__title">{p.name}</div>
      <div>{METRIC_LABEL[metric]}: <strong>{fmtNum(p.value)}</strong> ({p.pct.toFixed(1)}%)</div>
    </div>
  )
}

function Inner({ stats }: { stats: ContributorStat[] }) {
  const [metric, setMetric] = useState<Metric>('commits')
  if (stats.length === 0) return <EmptyState title="Немає даних про внесок за вибраний період" />

  const total = stats.reduce((s, c) => s + c[metric], 0) || 1
  const rows = [...stats].sort((a, b) => b[metric] - a[metric]).map((c) => ({ name: c.contributor, value: c[metric], pct: (c[metric] / total) * 100 }))
  const bars = rows.slice(0, 10)
  const pie = rows.length > 7
    ? [...rows.slice(0, 7), (() => { const rest = rows.slice(7); const v = rest.reduce((s, r) => s + r.value, 0); return { name: OTHERS, value: v, pct: (v / total) * 100 } })()]
    : rows
  const fill = (name: string) => (name === OTHERS ? COLORS.ink3 : colorFor(name))

  return (
    <>
      <div className="section__tools">
        <div className="segs" role="group" aria-label="Показник">
          {(Object.keys(METRIC_LABEL) as Metric[]).map((m) => (
            <button key={m} className={`seg ${m === metric ? 'seg--on' : ''}`} onClick={() => setMetric(m)} aria-pressed={m === metric}>{METRIC_LABEL[m]}</button>
          ))}
        </div>
      </div>
      <div className="duo">
        <div className="chart" role="img" aria-label="Стовпчаста діаграма внеску учасників">
          <ResponsiveContainer width="100%" height={Math.max(160, bars.length * 34 + 24)}>
            <BarChart data={bars} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }} barCategoryGap={8}>
              <XAxis type="number" hide />
              <YAxis type="category" dataKey="name" width={112} tickLine={false} axisLine={false} tick={{ fill: COLORS.ink2, fontSize: 13 }} />
              <Tooltip content={<ValueTip metric={metric} />} cursor={{ fill: 'rgba(19,32,43,.05)' }} />
              <Bar dataKey="value" radius={[0, 3, 3, 0]} isAnimationActive={false}>
                {bars.map((b) => <Cell key={b.name} fill={fill(b.name)} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="chart chart--pie" role="img" aria-label="Кругова діаграма розподілу внеску">
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Tooltip content={<ValueTip metric={metric} />} />
              <Pie data={pie} dataKey="value" nameKey="name" innerRadius={58} outerRadius={92} paddingAngle={1.5} stroke="#fff" strokeWidth={2} isAnimationActive={false}>
                {pie.map((p) => <Cell key={p.name} fill={fill(p.name)} />)}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="tablewrap">
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Учасник</th>
              <th scope="col" className="num">Коміти</th>
              <th scope="col" className="share-col">Частка</th>
              <th scope="col" className="num">Додано</th>
              <th scope="col" className="num">Видалено</th>
              <th scope="col" className="num">Обсяг змін</th>
            </tr>
          </thead>
          <tbody>
            {stats.map((c) => (
              <tr key={c.contributor}>
                <th scope="row"><span className="dot" style={{ background: colorFor(c.contributor) }} aria-hidden="true" />{c.contributor}</th>
                <td className="num">{fmtNum(c.commits)}</td>
                <td className="share-col">
                  <span className="meter"><span style={{ width: `${Math.max(2, c.share)}%`, background: colorFor(c.contributor) }} /></span>
                  <span className="meter__label">{c.share.toFixed(1)}%</span>
                </td>
                <td className="num tone-add">+{fmtNum(c.additions)}</td>
                <td className="num tone-del">−{fmtNum(c.deletions)}</td>
                <td className="num">{fmtNum(c.churn)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

export function ContributorsPanel({ repoId, filters }: { repoId: number; filters: Filters }) {
  const stats = useContributorStats(repoId, filters)
  return (
    <section className="section" aria-labelledby="contrib-h">
      <h2 id="contrib-h">Внесок учасників</h2>
      <QueryBoundary query={stats} height={260}>{(data) => <Inner stats={data} />}</QueryBoundary>
    </section>
  )
}
