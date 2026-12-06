// Відповідає DTO з backend/app/presentation/schemas.py
export type Role = 'ADMIN' | 'MANAGER' | 'MEMBER'
export type SyncStatus = 'RUNNING' | 'WAITING_RATE_LIMIT' | 'DONE' | 'FAILED'
export type GroupBy = 'day' | 'week' | 'month'

export interface User {
  id: number
  email: string
  name: string
  role: Role
  is_active: boolean
  email_verified: boolean
  created_at: string
}

export interface CaptchaConfig {
  enabled: boolean
  site_key: string | null
}

export interface Message {
  message: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Repository {
  id: number
  owner: string
  name: string
  is_private: boolean
  default_branch: string
  last_synced_at: string | null
}

export interface SyncJob {
  id: number
  repository_id: number
  status: SyncStatus
  items_loaded: number
  started_at: string
  finished_at: string | null
  rate_limit_reset_at: string | null
  error_message: string | null
}

export interface ConnectResponse {
  repository: Repository
  sync_job: SyncJob
}

export interface SyncStatusResponse {
  repository_id: number
  last_synced_at: string | null
  job: SyncJob | null
}

export interface FilterOptions {
  branches: string[]
  contributors: { login: string; commits: number }[]
  first_commit_date: string | null
  last_commit_date: string | null
}

export interface Totals {
  commits: number
  additions: number
  deletions: number
  contributors: number
  active_days: number
}

export interface Summary {
  repository: Repository
  date_from: string
  date_to: string
  totals: Totals
  session_id: number
}

export interface ContributorStat {
  contributor: string
  commits: number
  share: number
  additions: number
  deletions: number
  churn: number
}

export interface ActivityPoint {
  period: string
  commits: number
  additions: number
  deletions: number
}

export interface Heatmap {
  matrix: number[][]
  max_value: number
  total: number
}

export interface StalePullRequest {
  number: number
  title: string
  author: string
  age_days: number
}

export interface PullRequestStats {
  total: number
  merged: number
  open: number
  closed_unmerged: number
  merge_rate: number
  avg_hours_to_merge: number | null
  median_hours_to_merge: number | null
  stale_open: StalePullRequest[]
}

export interface Alert {
  code: 'NO_ACTIVITY' | 'INACTIVITY_PERIOD' | 'CONTRIBUTOR_INACTIVE' | 'WORKLOAD_IMBALANCE' | string
  severity: 'info' | 'warning' | 'critical' | string
  message: string
  details: Record<string, unknown>
}

export interface Commit {
  sha: string
  contributor: string
  message: string
  authored_at: string
  additions: number
  deletions: number
}

export interface CommitPage {
  items: Commit[]
  total: number
  limit: number
  offset: number
}

export interface ComparisonSide {
  label: string
  date_from: string
  date_to: string
  contributor: string | null
  totals: Totals
  pull_requests: PullRequestStats
}

export interface Comparison {
  mode: 'contributors' | 'periods'
  a: ComparisonSide
  b: ComparisonSide
  delta: { commits: number; additions: number; deletions: number; prs_merged: number }
}

export interface HistoryItem {
  id: number
  repository: string
  branch: string | null
  contributor: string | null
  date_from: string
  date_to: string
  created_at: string
  reports: string[]
}

/** Фільтри дашборду; зберігаються в URL. */
export interface Filters {
  from?: string
  to?: string
  branch?: string
  contributor?: string
}
