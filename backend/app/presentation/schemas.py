from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field

from app.domain.entities import PRState, Role, SyncStatus


# ---- auth
class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    captcha_token: str | None = Field(default=None, description="Токен віджета reCAPTCHA")


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: Role
    is_active: bool
    email_verified: bool
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class EmailIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class MessageOut(BaseModel):
    message: str


class CaptchaConfigOut(BaseModel):
    enabled: bool
    site_key: str | None = None


# ---- repositories
class ConnectIn(BaseModel):
    url: str = Field(min_length=3, max_length=300, examples=["https://github.com/owner/repo"])
    token: str | None = Field(default=None, description="Personal Access Token (лише для приватних репозиторіїв)")


class RepositoryOut(BaseModel):
    id: int
    owner: str
    name: str
    is_private: bool
    default_branch: str
    last_synced_at: datetime | None


class SyncJobOut(BaseModel):
    id: int
    repository_id: int
    status: SyncStatus
    items_loaded: int
    started_at: datetime
    finished_at: datetime | None
    rate_limit_reset_at: datetime | None
    error_message: str | None


class ConnectOut(BaseModel):
    repository: RepositoryOut
    sync_job: SyncJobOut


class SyncStatusOut(BaseModel):
    repository_id: int
    last_synced_at: datetime | None
    job: SyncJobOut | None


class ContributorOption(BaseModel):
    login: str
    commits: int


class FilterOptionsOut(BaseModel):
    branches: list[str]
    contributors: list[ContributorOption]
    first_commit_date: date | None
    last_commit_date: date | None


# ---- stats
class TotalsOut(BaseModel):
    commits: int
    additions: int
    deletions: int
    contributors: int
    active_days: int


class SummaryOut(BaseModel):
    repository: RepositoryOut
    date_from: date
    date_to: date
    totals: TotalsOut
    session_id: int


class CommitOut(BaseModel):
    sha: str
    contributor: str
    message: str
    authored_at: datetime
    additions: int
    deletions: int


class CommitPageOut(BaseModel):
    items: list[CommitOut]
    total: int
    limit: int
    offset: int


class ContributorStatOut(BaseModel):
    contributor: str
    commits: int
    share: float
    additions: int
    deletions: int
    churn: int


class ActivityPointOut(BaseModel):
    period: date
    commits: int
    additions: int
    deletions: int


class HeatmapOut(BaseModel):
    matrix: list[list[int]] = Field(description="7 рядків (Пн..Нд) × 24 стовпці (години, UTC)")
    max_value: int
    total: int


class StalePROut(BaseModel):
    number: int
    title: str
    author: str
    age_days: float


class PullRequestStatsOut(BaseModel):
    total: int
    merged: int
    open: int
    closed_unmerged: int
    merge_rate: float
    avg_hours_to_merge: float | None
    median_hours_to_merge: float | None
    stale_open: list[StalePROut]


class AlertOut(BaseModel):
    code: str
    severity: str
    message: str
    details: dict


class ComparisonSideOut(BaseModel):
    label: str
    date_from: date
    date_to: date
    contributor: str | None
    totals: TotalsOut
    pull_requests: PullRequestStatsOut


class ComparisonDeltaOut(BaseModel):
    commits: int
    additions: int
    deletions: int
    prs_merged: int


class ComparisonOut(BaseModel):
    mode: str
    a: ComparisonSideOut
    b: ComparisonSideOut
    delta: ComparisonDeltaOut


class HistoryItemOut(BaseModel):
    id: int
    repository: str
    branch: str | None
    contributor: str | None
    date_from: date
    date_to: date
    created_at: datetime
    reports: list[str]


# ---- admin
class RoleIn(BaseModel):
    role: Role


class StatusIn(BaseModel):
    is_active: bool


class IntegrationIn(BaseModel):
    client_id: str = Field(min_length=1, max_length=100)
    client_secret: str = Field(min_length=1, max_length=500)


class IntegrationOut(BaseModel):
    client_id: str | None
    has_secret: bool
    updated_at: datetime | None
    updated_by: int | None
