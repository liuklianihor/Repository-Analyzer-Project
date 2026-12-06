import { useState } from 'react'
import { useCommits } from '../api/hooks'
import type { Filters } from '../api/types'
import { firstLine, fmtDateTime, fmtNum } from '../libr/format'
import { colorFor } from '../libr/theme'
import { EmptyState, QueryBoundary } from './QueryBoundary'

const PAGE = 20

export function CommitsTable({ repoId, filters, githubUrl }: { repoId: number; filters: Filters; githubUrl: string }) {
  const [offset, setOffset] = useState(0)
  const commits = useCommits(repoId, filters, PAGE, offset)
  return (
    <section className="section" aria-labelledby="commits-h">
      <h2 id="commits-h">Коміти</h2>
      <QueryBoundary query={commits} height={320}>
        {(page) =>
          page.total === 0 ? (
            <EmptyState title="Комітів за вибраними фільтрами немає" />
          ) : (
            <>
              <div className="tablewrap">
                <table className="table table--commits">
                  <thead>
                    <tr>
                      <th scope="col">Коміт</th>
                      <th scope="col">Повідомлення</th>
                      <th scope="col">Автор</th>
                      <th scope="col">Дата</th>
                      <th scope="col" className="num">Зміни</th>
                    </tr>
                  </thead>
                  <tbody>
                    {page.items.map((c) => (
                      <tr key={c.sha}>
                        <td><a className="mono" href={`${githubUrl}/commit/${c.sha}`} target="_blank" rel="noreferrer">{c.sha.slice(0, 7)}</a></td>
                        <td className="msg" title={c.message}>{firstLine(c.message)}</td>
                        <td className="nowrap"><span className="dot" style={{ background: colorFor(c.contributor) }} aria-hidden="true" />{c.contributor}</td>
                        <td className="nowrap">{fmtDateTime(c.authored_at)}</td>
                        <td className="num nowrap"><span className="tone-add">+{fmtNum(c.additions)}</span> <span className="tone-del">−{fmtNum(c.deletions)}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pager">
                <span className="muted">{fmtNum(page.offset + 1)}–{fmtNum(Math.min(page.offset + PAGE, page.total))} із {fmtNum(page.total)}</span>
                <div>
                  <button className="btn" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Попередні</button>
                  <button className="btn" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)}>Наступні</button>
                </div>
              </div>
            </>
          )
        }
      </QueryBoundary>
    </section>
  )
}
