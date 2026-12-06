from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum


def utcnow() -> datetime:
    """Наївний UTC-час (так зберігається у БД)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(str, Enum):
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    MEMBER = "MEMBER"


class SyncStatus(str, Enum):
    RUNNING = "RUNNING"
    WAITING_RATE_LIMIT = "WAITING_RATE_LIMIT"
    DONE = "DONE"
    FAILED = "FAILED"


class TokenPurpose(str, Enum):
    ACTIVATION = "ACTIVATION"
    PASSWORD_RESET = "PASSWORD_RESET"


class PRState(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    MERGED = "MERGED"


@dataclass
class User:
    email: str
    name: str
    password_hash: str
    role: Role = Role.MEMBER
    is_active: bool = True
    email_verified: bool = False
    id: int | None = None
    created_at: datetime | None = None


@dataclass
class RepositoryEntity:
    id: int
    owner: str
    name: str
    is_private: bool
    default_branch: str
    last_synced_at: datetime | None


@dataclass
class SyncJob:
    id: int
    repository_id: int
    status: SyncStatus
    items_loaded: int
    started_at: datetime
    finished_at: datetime | None = None
    rate_limit_reset_at: datetime | None = None
    error_message: str | None = None

    @property
    def is_active(self) -> bool:
        return self.status in (SyncStatus.RUNNING, SyncStatus.WAITING_RATE_LIMIT)


@dataclass(frozen=True)
class AnalysisFilter:
    date_from: date
    date_to: date
    branch: str | None = None
    contributor: str | None = None


# --- Спрощені записи для чистих обчислень метрик ---
@dataclass(frozen=True)
class CommitRecord:
    sha: str
    contributor: str
    authored_at: datetime
    additions: int
    deletions: int


@dataclass(frozen=True)
class PullRequestRecord:
    number: int
    title: str
    author: str
    state: PRState
    created_at: datetime
    merged_at: datetime | None = None
    closed_at: datetime | None = None


@dataclass(frozen=True)
class CommitItem:
    sha: str
    contributor: str
    message: str
    authored_at: datetime
    additions: int
    deletions: int


# --- DTO, які повертає GitHub-шлюз ---
@dataclass(frozen=True)
class GHRepository:
    owner: str
    name: str
    is_private: bool
    default_branch: str
    scopes: str = ""


@dataclass(frozen=True)
class GHCommit:
    sha: str
    author_login: str
    author_name: str | None
    authored_at: datetime
    message: str
    additions: int = 0
    deletions: int = 0


@dataclass(frozen=True)
class GHPullRequest:
    number: int
    title: str
    author_login: str
    state: PRState
    base_ref: str | None
    created_at: datetime
    merged_at: datetime | None
    closed_at: datetime | None


@dataclass
class AnalysisSessionInfo:
    id: int
    repository: str
    branch: str | None
    contributor: str | None
    date_from: date
    date_to: date
    created_at: datetime
    reports: list[str] = field(default_factory=list)


@dataclass
class EmailToken:
    """Одноразовий токен із листа. У БД зберігається лише SHA-256 від токена."""
    id: int
    user_id: int
    purpose: TokenPurpose
    created_at: datetime
    expires_at: datetime
    used_at: datetime | None = None

    def is_valid(self, now: datetime) -> bool:
        return self.used_at is None and self.expires_at > now


@dataclass(frozen=True)
class Mail:
    to: str
    subject: str
    body: str
