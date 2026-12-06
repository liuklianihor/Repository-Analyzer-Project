import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { isJobActive, useFilterOptions, useStartSync, useSummary, useSyncStatus } from '../api/hooks'
import { downloadFile } from '../api/client'
import type { Filters } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { ActivityChart } from '../components/ActivityChart'
import { AlertsPanel } from '../components/AlertsPanel'
import { CommitsTable } from '../components/CommitsTable'
import { ContributorsPanel } from '../components/ContributorsPanel'
import { FiltersBar } from '../components/FiltersBar'
import { HeatmapPanel } from '../components/HeatmapPanel'
import { PullRequestsPanel } from '../components/PullRequestsPanel'
import { EmptyState, ErrorState, Skeleton } from '../components/QueryBoundary'
import { SyncBanner } from '../components/SyncBanner'
import { useToast } from '../components/Toast'
import { TotalsStrip } from '../components/TotalsStrip'
import { autoGroup } from '../libr/bands'
import { daysBetween, fmtDay, fmtRelative, toISODate } from '../libr/format'
import { useFilters } from '../libr/useFilters'

export function DashboardPage() {
  const id = Number(useParams().id)
  const { filters, group, update, reset, active } = useFilters()
  const { hasRole } = useAuth()
  const canReport = hasRole('ADMIN', 'MANAGER')
  const toast = useToast()
  const qc = useQueryClient()

  const sync = useSyncStatus(id)
  const startSync = useStartSync(id)
  const summary = useSummary(id, filters)
  const options = useFilterOptions(id)
  const [exporting, setExporting] = useState<'pdf' | 'csv' | null>(null)

  // Поки йде завантаження — оновлюємо графіки; після завершення — усе, включно з підсумком.
  const job = sync.data?.job
  const prev = useRef<{ active: boolean; loaded: number } | null>(null)
  useEffect(() => {
    const now = { active: isJobActive(job), loaded: job?.items_loaded ?? 0 }
    const before = prev.current
    prev.current = now
    if (!before) return
    if (before.active && !now.active) {
      qc.invalidateQueries({ queryKey: ['repo', id] })
      if (job?.status === 'DONE') toast('Дані оновлено')
      if (job?.status === 'FAILED') toast('Не вдалося оновити дані', 'error')
    } else if (now.active && now.loaded !== before.loaded) {
      qc.invalidateQueries({ queryKey: ['repo', id], predicate: (q) => q.queryKey[2] !== 'summary' && q.queryKey[2] !== 'sync' })
    }
  }, [job, qc, id, toast])

  if (!Number.isFinite(id)) return <ErrorState message="Некоректний ідентифікатор репозиторію." />
  if (summary.isError && !summary.data) {
    return (
      <>
        <ErrorState message={summary.error.message} onRetry={() => summary.refetch()} />
        <p><Link to="/repositories">← До списку репозиторіїв</Link></p>
      </>
    )
  }

  const repo = summary.data?.repository
  const githubUrl = repo ? `https://github.com/${repo.owner}/${repo.name}` : ''
  const lastSynced = sync.data?.last_synced_at ?? repo?.last_synced_at
  const syncing = isJobActive(job)

  const from = filters.from ?? options.data?.first_commit_date ?? undefined
  const to = filters.to ?? toISODate(new Date())
  const effectiveGroup = group ?? (from ? autoGroup(daysBetween(from, to)) : undefined)

  const doExport = async (format: 'pdf' | 'csv') => {
    setExporting(format)
    try {
      await downloadFile(`/repositories/${id}/export`, { format, ...(filters as Record<string, string | undefined>) }, `report.${format}`)
    } catch (e) {
      toast(e instanceof Error ? e.message : 'Не вдалося сформувати звіт', 'error')
    } finally {
      setExporting(null)
    }
  }

  const f: Filters = filters
  const noData = summary.data && summary.data.totals.commits === 0

  return (
    <>
      <div className="pagehead">
        <div>
          <p className="crumb"><Link to="/repositories">Репозиторії</Link></p>
          {repo ? (
            <h1>
              <a href={githubUrl} target="_blank" rel="noreferrer" className="h1link"><span className="repo__owner">{repo.owner}/</span>{repo.name}</a>
              {repo.is_private && <span className="chip chip--lg">Приватний</span>}
            </h1>
          ) : (
            <h1>Репозиторій</h1>
          )}
          <p className="muted">
            {lastSynced ? `Дані оновлено ${fmtRelative(lastSynced)}` : 'Дані ще не завантажені'}
            {summary.data && <> · Період: {fmtDay(summary.data.date_from)} — {fmtDay(summary.data.date_to)}</>}
          </p>
        </div>
        <div className="actions">
          <button className="btn" onClick={() => startSync.mutate(undefined, { onError: (e) => toast(e.message, 'error') })} disabled={syncing || startSync.isPending}>
            Оновити дані
          </button>
          {canReport && (
            <>
              <Link to={`/repositories/${id}/compare`} className="btn">Порівняти</Link>
              <button className="btn" onClick={() => doExport('pdf')} disabled={!!exporting}>{exporting === 'pdf' ? 'Формуємо…' : 'Звіт PDF'}</button>
              <button className="btn" onClick={() => doExport('csv')} disabled={!!exporting}>{exporting === 'csv' ? 'Формуємо…' : 'Звіт CSV'}</button>
            </>
          )}
        </div>
      </div>

      <SyncBanner status={sync.data} onRetry={() => startSync.mutate()} retrying={startSync.isPending} />
      <FiltersBar repoId={id} filters={filters} active={active} onChange={update} onReset={reset} />

      <div className="sheet">
        {summary.isPending ? (
          <Skeleton height={90} />
        ) : summary.data ? (
          <TotalsStrip totals={summary.data.totals} />
        ) : null}

        {noData ? (
          <EmptyState title={active ? 'За вибраними фільтрами комітів немає' : syncing ? 'Чекаємо на перші дані з GitHub' : 'У репозиторії поки немає комітів'}>
            {active ? 'Змініть або скиньте фільтри, щоб побачити статистику.' : syncing ? 'Графіки з’являться, щойно завантажаться перші коміти.' : 'Натисніть «Оновити дані», якщо вони з’явилися на GitHub нещодавно.'}
          </EmptyState>
        ) : (
          <>
            <AlertsPanel repoId={id} filters={f} />
            <ActivityChart repoId={id} filters={f} group={effectiveGroup} onGroup={(g) => update({ group: g })} />
            <ContributorsPanel repoId={id} filters={f} />
            <HeatmapPanel repoId={id} filters={f} />
            <PullRequestsPanel repoId={id} filters={f} />
            <CommitsTable key={JSON.stringify(f)} repoId={id} filters={f} githubUrl={githubUrl} />
          </>
        )}
      </div>
    </>
  )
}
