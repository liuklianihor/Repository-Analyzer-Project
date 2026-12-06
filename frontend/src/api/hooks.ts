import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type {
  ActivityPoint, Alert, CaptchaConfig, Comparison, CommitPage, ConnectResponse, ContributorStat, Filters, FilterOptions,
  GroupBy, Heatmap, HistoryItem, PullRequestStats, Repository, Role, Summary, SyncJob, SyncStatusResponse, User,
} from './types'

const ACTIVE_JOB_MAX_AGE_MS = 2 * 60 * 60 * 1000 // як і на бекенді: «завислі» завдання не вважаються активними

export function isJobActive(job: SyncJob | null | undefined): boolean {
  if (!job || (job.status !== 'RUNNING' && job.status !== 'WAITING_RATE_LIMIT')) return false
  return Date.now() - new Date(job.started_at + 'Z').getTime() < ACTIVE_JOB_MAX_AGE_MS
}

const repoKey = (id: number) => ['repo', id] as const
const filterParams = (f: Filters) => ({ from: f.from, to: f.to, branch: f.branch, contributor: f.contributor })

// ---------- репозиторії ----------
export const useRepositories = () =>
  useQuery({ queryKey: ['repositories'], queryFn: () => api<Repository[]>('/repositories') })

export function useConnectRepository() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { url: string; token?: string }) => api<ConnectResponse>('/repositories', { method: 'POST', body }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['repositories'] }),
  })
}

export function useDeleteRepository() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api<void>(`/repositories/${id}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['repositories'] }),
  })
}

export function useStartSync(id: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => api<ConnectResponse>(`/repositories/${id}/sync`, { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: [...repoKey(id), 'sync'] }),
  })
}

/** Статус синхронізації; поки завантаження триває — опитується кожні 2 с. */
export const useSyncStatus = (id: number) =>
  useQuery({
    queryKey: [...repoKey(id), 'sync'],
    queryFn: () => api<SyncStatusResponse>(`/repositories/${id}/sync-status`),
    refetchInterval: (q) => (isJobActive(q.state.data?.job) ? 2000 : false),
  })

// ---------- статистика ----------
export const useFilterOptions = (id: number) =>
  useQuery({ queryKey: [...repoKey(id), 'filters'], queryFn: () => api<FilterOptions>(`/repositories/${id}/filters`) })

export const useSummary = (id: number, f: Filters) =>
  useQuery({
    queryKey: [...repoKey(id), 'summary', f],
    queryFn: () => api<Summary>(`/repositories/${id}/stats/summary`, { params: filterParams(f) }),
    placeholderData: keepPreviousData,
  })

export const useContributorStats = (id: number, f: Filters) =>
  useQuery({
    queryKey: [...repoKey(id), 'contributors', f],
    queryFn: () => api<ContributorStat[]>(`/repositories/${id}/stats/contributors`, { params: filterParams(f) }),
    placeholderData: keepPreviousData,
  })

export const useActivity = (id: number, f: Filters, groupBy: GroupBy | undefined) =>
  useQuery({
    queryKey: [...repoKey(id), 'activity', f, groupBy],
    queryFn: () =>
      api<ActivityPoint[]>(`/repositories/${id}/stats/activity`, { params: { ...filterParams(f), group_by: groupBy } }),
    enabled: !!groupBy,
    placeholderData: keepPreviousData,
  })

export const useHeatmap = (id: number, f: Filters) =>
  useQuery({
    queryKey: [...repoKey(id), 'heatmap', f],
    queryFn: () => api<Heatmap>(`/repositories/${id}/stats/heatmap`, { params: filterParams(f) }),
    placeholderData: keepPreviousData,
  })

export const usePullRequestStats = (id: number, f: Filters) =>
  useQuery({
    queryKey: [...repoKey(id), 'pull-requests', f],
    queryFn: () => api<PullRequestStats>(`/repositories/${id}/stats/pull-requests`, { params: filterParams(f) }),
    placeholderData: keepPreviousData,
  })

export const useAlerts = (id: number, f: Filters) =>
  useQuery({
    queryKey: [...repoKey(id), 'alerts', f],
    queryFn: () => api<Alert[]>(`/repositories/${id}/stats/alerts`, { params: filterParams(f) }),
    placeholderData: keepPreviousData,
  })

export const useCommits = (id: number, f: Filters, limit: number, offset: number) =>
  useQuery({
    queryKey: [...repoKey(id), 'commits', f, limit, offset],
    queryFn: () => api<CommitPage>(`/repositories/${id}/commits`, { params: { ...filterParams(f), limit, offset } }),
    placeholderData: keepPreviousData,
  })

export type CompareRequest =
  | { mode: 'contributors'; a: string; b: string; from?: string; to?: string; branch?: string }
  | { mode: 'periods'; a_from: string; a_to: string; b_from: string; b_to: string; branch?: string; contributor?: string }

export const useCompare = (id: number, req: CompareRequest | null) =>
  useQuery({
    queryKey: [...repoKey(id), 'compare', req],
    queryFn: () => api<Comparison>(`/repositories/${id}/compare`, { params: req as Record<string, string> }),
    enabled: !!req,
  })

// ---------- історія та адміністрування ----------
export const useHistory = () => useQuery({ queryKey: ['history'], queryFn: () => api<HistoryItem[]>('/analysis-history') })

export const useUsers = () => useQuery({ queryKey: ['users'], queryFn: () => api<User[]>('/users') })

export function useChangeRole() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (v: { id: number; role: Role }) => api<User>(`/users/${v.id}/role`, { method: 'PATCH', body: { role: v.role } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })
}

export function useChangeStatus() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (v: { id: number; is_active: boolean }) =>
      api<User>(`/users/${v.id}/status`, { method: 'PATCH', body: { is_active: v.is_active } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })
}

// ---------- публічні налаштування ----------
export const useCaptchaConfig = () =>
  useQuery({
    queryKey: ['captcha-config'],
    queryFn: () => api<CaptchaConfig>('/auth/captcha-config', { auth: false }),
    staleTime: Infinity,
  })
