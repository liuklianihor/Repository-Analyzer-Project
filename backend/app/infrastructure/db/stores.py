"""SQLAlchemy-реалізації портів Domain. Усі методи роблять flush; commit — через UnitOfWork."""
from datetime import date, datetime, time, timedelta
from enum import Enum

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.domain.entities import (
    AnalysisFilter, AnalysisSessionInfo, CommitItem, CommitRecord, EmailToken, GHCommit, GHPullRequest, PRState,
    PullRequestRecord, RepositoryEntity, Role, SyncJob, SyncStatus, TokenPurpose, User, utcnow,
)

from .models import (
    AccessTokenModel, AnalysisSessionModel, BranchModel, CommitBranchModel, CommitModel, ContributorModel,
    EmailTokenModel, LoginAttemptModel, PullRequestModel, ReportModel, RepositoryModel, SyncJobModel, UserModel,
    UserRepositoryModel,
)

ACTIVE_JOB_MAX_AGE = timedelta(hours=2)  # «завислі» завдання (падіння процесу) не блокують нові


class SqlUnitOfWork:
    def __init__(self, session: Session):
        self.session = session

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()


# ---------------------------------------------------------------- users
def _user(m: UserModel) -> User:
    return User(
        id=m.id, email=m.email, name=m.name, password_hash=m.password_hash, role=Role(m.role),
        is_active=m.is_active, email_verified=m.email_verified, created_at=m.created_at,
    )


class SqlUserStore:
    def __init__(self, s: Session):
        self.s = s

    def add(self, user: User) -> User:
        m = UserModel(
            email=user.email, name=user.name, password_hash=user.password_hash,
            role=user.role.value, is_active=user.is_active, email_verified=user.email_verified,
        )
        self.s.add(m)
        self.s.flush()
        return _user(m)

    def get(self, user_id: int) -> User | None:
        m = self.s.get(UserModel, user_id)
        return _user(m) if m else None

    def get_by_email(self, email: str) -> User | None:
        m = self.s.scalar(select(UserModel).where(UserModel.email == email))
        return _user(m) if m else None

    def list(self) -> list[User]:
        return [_user(m) for m in self.s.scalars(select(UserModel).order_by(UserModel.id))]

    def update(
        self, user_id: int, role: Role | None = None, is_active: bool | None = None,
        email_verified: bool | None = None, password_hash: str | None = None,
    ) -> User | None:
        m = self.s.get(UserModel, user_id)
        if m is None:
            return None
        if role is not None:
            m.role = role.value
        if is_active is not None:
            m.is_active = is_active
        if email_verified is not None:
            m.email_verified = email_verified
        if password_hash is not None:
            m.password_hash = password_hash
        self.s.flush()
        return _user(m)


# ---------------------------------------------------------------- repositories
def _repo(m: RepositoryModel) -> RepositoryEntity:
    return RepositoryEntity(m.id, m.owner, m.name, m.is_private, m.default_branch, m.last_synced_at)


def _job(m: SyncJobModel) -> SyncJob:
    return SyncJob(
        id=m.id, repository_id=m.repository_id, status=SyncStatus(m.status), items_loaded=m.items_loaded,
        started_at=m.started_at, finished_at=m.finished_at, rate_limit_reset_at=m.rate_limit_reset_at,
        error_message=m.error_message,
    )


class SqlRepositoryStore:
    def __init__(self, s: Session):
        self.s = s

    def get_or_create(self, owner: str, name: str, is_private: bool, default_branch: str) -> RepositoryEntity:
        m = self.s.scalar(select(RepositoryModel).where(RepositoryModel.owner == owner, RepositoryModel.name == name))
        if m is None:
            m = RepositoryModel(owner=owner, name=name, is_private=is_private, default_branch=default_branch)
            self.s.add(m)
        else:
            m.is_private, m.default_branch = is_private, default_branch
        self.s.flush()
        return _repo(m)

    def get(self, repo_id: int) -> RepositoryEntity | None:
        m = self.s.get(RepositoryModel, repo_id)
        return _repo(m) if m else None

    def delete(self, repo_id: int) -> None:
        self.s.execute(delete(RepositoryModel).where(RepositoryModel.id == repo_id))

    def mark_synced(self, repo_id: int, at: datetime) -> None:
        self.s.get(RepositoryModel, repo_id).last_synced_at = at
        self.s.flush()

    # --- доступ
    def link_user(self, user_id: int, repo_id: int, token_id: int | None) -> None:
        link = self.s.get(UserRepositoryModel, (user_id, repo_id))
        if link is None:
            self.s.add(UserRepositoryModel(user_id=user_id, repository_id=repo_id, token_id=token_id))
        elif token_id is not None:
            link.token_id = token_id
        self.s.flush()

    def unlink_user(self, user_id: int, repo_id: int) -> None:
        self.s.execute(
            delete(UserRepositoryModel).where(
                UserRepositoryModel.user_id == user_id, UserRepositoryModel.repository_id == repo_id
            )
        )

    def count_links(self, repo_id: int) -> int:
        return self.s.scalar(
            select(func.count()).select_from(UserRepositoryModel).where(UserRepositoryModel.repository_id == repo_id)
        )

    def user_has_access(self, user_id: int, repo_id: int) -> bool:
        return self.s.get(UserRepositoryModel, (user_id, repo_id)) is not None

    def list_for_user(self, user_id: int) -> list[RepositoryEntity]:
        q = (
            select(RepositoryModel)
            .join(UserRepositoryModel, UserRepositoryModel.repository_id == RepositoryModel.id)
            .where(UserRepositoryModel.user_id == user_id)
            .order_by(UserRepositoryModel.added_at.desc())
        )
        return [_repo(m) for m in self.s.scalars(q)]

    def get_link_token_id(self, user_id: int, repo_id: int) -> int | None:
        link = self.s.get(UserRepositoryModel, (user_id, repo_id))
        return link.token_id if link else None

    # --- токени
    def add_token(self, user_id: int, token_type: str, encrypted_value: str, scope: str) -> int:
        m = AccessTokenModel(
            user_id=user_id, token_type=token_type, encrypted_value=encrypted_value, scope=scope[:100]
        )
        self.s.add(m)
        self.s.flush()
        return m.id

    def get_encrypted_token(self, token_id: int) -> str | None:
        m = self.s.get(AccessTokenModel, token_id)
        return m.encrypted_value if m and m.revoked_at is None else None

    # --- завдання синхронізації
    def create_job(self, repo_id: int) -> SyncJob:
        m = SyncJobModel(repository_id=repo_id, status=SyncStatus.RUNNING.value)
        self.s.add(m)
        self.s.flush()
        return _job(m)

    def update_job(self, job_id: int, **fields) -> None:
        m = self.s.get(SyncJobModel, job_id)
        for key, value in fields.items():
            setattr(m, key, value.value if isinstance(value, Enum) else value)
        self.s.flush()

    def latest_job(self, repo_id: int) -> SyncJob | None:
        m = self.s.scalar(
            select(SyncJobModel).where(SyncJobModel.repository_id == repo_id).order_by(SyncJobModel.id.desc()).limit(1)
        )
        return _job(m) if m else None

    def active_job(self, repo_id: int) -> SyncJob | None:
        m = self.s.scalar(
            select(SyncJobModel)
            .where(
                SyncJobModel.repository_id == repo_id,
                SyncJobModel.status.in_([SyncStatus.RUNNING.value, SyncStatus.WAITING_RATE_LIMIT.value]),
                SyncJobModel.started_at > utcnow() - ACTIVE_JOB_MAX_AGE,
            )
            .order_by(SyncJobModel.id.desc())
            .limit(1)
        )
        return _job(m) if m else None


# ---------------------------------------------------------------- data (commits, PR, ...)
class SqlDataStore:
    def __init__(self, s: Session):
        self.s = s

    def upsert_branches(self, repo_id: int, names: list[str]) -> dict[str, tuple[int, bool]]:
        existing = {
            m.name: m.id for m in self.s.scalars(select(BranchModel).where(BranchModel.repository_id == repo_id))
        }
        result: dict[str, tuple[int, bool]] = {}
        for name in dict.fromkeys(names):
            if name in existing:
                result[name] = (existing[name], False)
            else:
                m = BranchModel(repository_id=repo_id, name=name)
                self.s.add(m)
                self.s.flush()
                result[name] = (m.id, True)
        return result

    def existing_shas(self, repo_id: int, shas: list[str]) -> set[str]:
        if not shas:
            return set()
        rows = self.s.scalars(
            select(CommitModel.sha).where(CommitModel.repository_id == repo_id, CommitModel.sha.in_(shas))
        )
        return set(rows)

    def _ensure_contributors(self, names: dict[str, str | None]) -> dict[str, int]:
        if not names:
            return {}
        found = {
            login: cid
            for cid, login in self.s.execute(
                select(ContributorModel.id, ContributorModel.github_login).where(
                    ContributorModel.github_login.in_(list(names))
                )
            )
        }
        created = []
        for login, display in names.items():
            if login not in found:
                m = ContributorModel(github_login=login, display_name=(display or None) and display[:100])
                self.s.add(m)
                created.append((login, m))
        self.s.flush()
        for login, m in created:
            found[login] = m.id
        return found

    def save_commits(self, repo_id: int, branch_id: int, commits: list[GHCommit]) -> int:
        commits = list({c.sha: c for c in commits}.values())
        if not commits:
            return 0
        shas = [c.sha for c in commits]
        existing = self.existing_shas(repo_id, shas)
        new = [c for c in commits if c.sha not in existing]

        contributors = self._ensure_contributors({c.author_login[:100]: c.author_name for c in new})
        for c in new:
            self.s.add(
                CommitModel(
                    repository_id=repo_id, contributor_id=contributors[c.author_login[:100]], sha=c.sha,
                    message=c.message, authored_at=c.authored_at, additions=c.additions, deletions=c.deletions,
                )
            )
        self.s.flush()

        ids = {
            sha: cid
            for cid, sha in self.s.execute(
                select(CommitModel.id, CommitModel.sha).where(
                    CommitModel.repository_id == repo_id, CommitModel.sha.in_(shas)
                )
            )
        }
        linked = set(
            self.s.scalars(
                select(CommitBranchModel.commit_id).where(
                    CommitBranchModel.branch_id == branch_id, CommitBranchModel.commit_id.in_(list(ids.values()))
                )
            )
        )
        for cid in ids.values():
            if cid not in linked:
                self.s.add(CommitBranchModel(commit_id=cid, branch_id=branch_id))
        self.s.flush()
        return len(new)

    def save_pull_requests(self, repo_id: int, prs: list[GHPullRequest], branch_ids: dict[str, int]) -> int:
        if not prs:
            return 0
        authors = self._ensure_contributors({p.author_login[:100]: None for p in prs})
        existing = {
            m.number: m
            for m in self.s.scalars(
                select(PullRequestModel).where(
                    PullRequestModel.repository_id == repo_id, PullRequestModel.number.in_([p.number for p in prs])
                )
            )
        }
        for p in prs:
            m = existing.get(p.number)
            if m is None:
                m = PullRequestModel(repository_id=repo_id, number=p.number)
                self.s.add(m)
            m.author_id = authors[p.author_login[:100]]
            m.base_branch_id = branch_ids.get(p.base_ref) if p.base_ref else None
            m.title = p.title[:255]
            m.state = p.state.value
            m.created_at, m.merged_at, m.closed_at = p.created_at, p.merged_at, p.closed_at
        self.s.flush()
        return len(prs)

    # --- вибірки для метрик
    @staticmethod
    def _bounds(flt: AnalysisFilter) -> tuple[datetime, datetime]:
        return datetime.combine(flt.date_from, time.min), datetime.combine(flt.date_to + timedelta(days=1), time.min)

    def commit_records(self, repo_id: int, flt: AnalysisFilter) -> list[CommitRecord]:
        start, end = self._bounds(flt)
        q = (
            select(
                CommitModel.sha, ContributorModel.github_login, CommitModel.authored_at,
                CommitModel.additions, CommitModel.deletions,
            )
            .join(ContributorModel, ContributorModel.id == CommitModel.contributor_id)
            .where(
                CommitModel.repository_id == repo_id, CommitModel.authored_at >= start, CommitModel.authored_at < end
            )
            .order_by(CommitModel.authored_at)
        )
        if flt.branch:
            q = q.where(
                CommitModel.id.in_(
                    select(CommitBranchModel.commit_id)
                    .join(BranchModel, BranchModel.id == CommitBranchModel.branch_id)
                    .where(BranchModel.repository_id == repo_id, BranchModel.name == flt.branch)
                )
            )
        if flt.contributor:
            q = q.where(ContributorModel.github_login == flt.contributor)
        return [CommitRecord(*row) for row in self.s.execute(q)]

    def pr_records(self, repo_id: int, flt: AnalysisFilter) -> list[PullRequestRecord]:
        start, end = self._bounds(flt)
        q = (
            select(
                PullRequestModel.number, PullRequestModel.title, ContributorModel.github_login,
                PullRequestModel.state, PullRequestModel.created_at, PullRequestModel.merged_at,
                PullRequestModel.closed_at,
            )
            .join(ContributorModel, ContributorModel.id == PullRequestModel.author_id)
            .where(
                PullRequestModel.repository_id == repo_id,
                PullRequestModel.created_at >= start,
                PullRequestModel.created_at < end,
            )
            .order_by(PullRequestModel.created_at)
        )
        if flt.branch:
            q = q.join(BranchModel, BranchModel.id == PullRequestModel.base_branch_id).where(
                BranchModel.name == flt.branch
            )
        if flt.contributor:
            q = q.where(ContributorModel.github_login == flt.contributor)
        return [
            PullRequestRecord(n, t, a, PRState(st), c, m, cl) for n, t, a, st, c, m, cl in self.s.execute(q)
        ]

    def list_commits(
        self, repo_id: int, flt: AnalysisFilter, limit: int, offset: int
    ) -> tuple[list[CommitItem], int]:
        start, end = self._bounds(flt)
        conditions = [
            CommitModel.repository_id == repo_id, CommitModel.authored_at >= start, CommitModel.authored_at < end
        ]
        if flt.branch:
            conditions.append(
                CommitModel.id.in_(
                    select(CommitBranchModel.commit_id)
                    .join(BranchModel, BranchModel.id == CommitBranchModel.branch_id)
                    .where(BranchModel.repository_id == repo_id, BranchModel.name == flt.branch)
                )
            )
        if flt.contributor:
            conditions.append(ContributorModel.github_login == flt.contributor)

        total = self.s.scalar(
            select(func.count())
            .select_from(CommitModel)
            .join(ContributorModel, ContributorModel.id == CommitModel.contributor_id)
            .where(*conditions)
        )
        rows = self.s.execute(
            select(
                CommitModel.sha, ContributorModel.github_login, CommitModel.message,
                CommitModel.authored_at, CommitModel.additions, CommitModel.deletions,
            )
            .join(ContributorModel, ContributorModel.id == CommitModel.contributor_id)
            .where(*conditions)
            .order_by(CommitModel.authored_at.desc(), CommitModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [CommitItem(*r) for r in rows], total

    def date_range(self, repo_id: int) -> tuple[date, date] | None:
        lo, hi = self.s.execute(
            select(func.min(CommitModel.authored_at), func.max(CommitModel.authored_at)).where(
                CommitModel.repository_id == repo_id
            )
        ).one()
        return (lo.date(), hi.date()) if lo else None

    def list_branches(self, repo_id: int) -> list[str]:
        return list(
            self.s.scalars(select(BranchModel.name).where(BranchModel.repository_id == repo_id).order_by(BranchModel.name))
        )

    def list_contributors(self, repo_id: int) -> list[tuple[str, int]]:
        q = (
            select(ContributorModel.github_login, func.count(CommitModel.id).label("n"))
            .join(CommitModel, CommitModel.contributor_id == ContributorModel.id)
            .where(CommitModel.repository_id == repo_id)
            .group_by(ContributorModel.github_login)
            .order_by(func.count(CommitModel.id).desc(), ContributorModel.github_login)
        )
        return [(login, n) for login, n in self.s.execute(q)]


# ---------------------------------------------------------------- history & integration
class SqlHistoryStore:
    def __init__(self, s: Session):
        self.s = s

    def add_session(self, user_id: int, repo_id: int, flt: AnalysisFilter) -> int:
        branch_id = contributor_id = None
        if flt.branch:
            branch_id = self.s.scalar(
                select(BranchModel.id).where(BranchModel.repository_id == repo_id, BranchModel.name == flt.branch)
            )
        if flt.contributor:
            contributor_id = self.s.scalar(
                select(ContributorModel.id).where(ContributorModel.github_login == flt.contributor)
            )
        m = AnalysisSessionModel(
            user_id=user_id, repository_id=repo_id, branch_id=branch_id, contributor_id=contributor_id,
            period_from=flt.date_from, period_to=flt.date_to,
        )
        self.s.add(m)
        self.s.flush()
        return m.id

    def add_report(self, session_id: int, fmt: str) -> int:
        m = ReportModel(session_id=session_id, format=fmt)
        self.s.add(m)
        self.s.flush()
        return m.id

    def list_for_user(self, user_id: int, limit: int = 50) -> list[AnalysisSessionInfo]:
        q = (
            select(
                AnalysisSessionModel, RepositoryModel.owner, RepositoryModel.name.label("repo_name"),
                BranchModel.name.label("branch_name"), ContributorModel.github_login,
            )
            .join(RepositoryModel, RepositoryModel.id == AnalysisSessionModel.repository_id)
            .outerjoin(BranchModel, BranchModel.id == AnalysisSessionModel.branch_id)
            .outerjoin(ContributorModel, ContributorModel.id == AnalysisSessionModel.contributor_id)
            .where(AnalysisSessionModel.user_id == user_id)
            .order_by(AnalysisSessionModel.created_at.desc(), AnalysisSessionModel.id.desc())
            .limit(limit)
        )
        rows = self.s.execute(q).all()
        reports: dict[int, list[str]] = {}
        if rows:
            ids = [r[0].id for r in rows]
            for sid, fmt in self.s.execute(
                select(ReportModel.session_id, ReportModel.format).where(ReportModel.session_id.in_(ids))
            ):
                reports.setdefault(sid, []).append(fmt)
        return [
            AnalysisSessionInfo(
                id=m.id, repository=f"{owner}/{name}", branch=branch, contributor=login,
                date_from=m.period_from, date_to=m.period_to, created_at=m.created_at,
                reports=reports.get(m.id, []),
            )
            for m, owner, name, branch, login in rows
        ]


# ---------------------------------------------------------------- one-time tokens & login attempts
def _email_token(m: EmailTokenModel) -> EmailToken:
    return EmailToken(
        id=m.id, user_id=m.user_id, purpose=TokenPurpose(m.purpose), created_at=m.created_at,
        expires_at=m.expires_at, used_at=m.used_at,
    )


class SqlEmailTokenStore:
    def __init__(self, s: Session):
        self.s = s

    def add(self, user_id: int, purpose: TokenPurpose, token_hash: str, expires_at: datetime) -> EmailToken:
        m = EmailTokenModel(user_id=user_id, purpose=purpose.value, token_hash=token_hash, expires_at=expires_at)
        self.s.add(m)
        self.s.flush()
        return _email_token(m)

    def find(self, token_hash: str, purpose: TokenPurpose) -> EmailToken | None:
        m = self.s.scalar(
            select(EmailTokenModel).where(
                EmailTokenModel.token_hash == token_hash, EmailTokenModel.purpose == purpose.value
            )
        )
        return _email_token(m) if m else None

    def mark_used(self, token_id: int, at: datetime) -> None:
        self.s.get(EmailTokenModel, token_id).used_at = at
        self.s.flush()

    def delete_unused(self, user_id: int, purpose: TokenPurpose) -> None:
        self.s.execute(
            delete(EmailTokenModel).where(
                EmailTokenModel.user_id == user_id, EmailTokenModel.purpose == purpose.value,
                EmailTokenModel.used_at.is_(None),
            )
        )

    def last_created_at(self, user_id: int, purpose: TokenPurpose) -> datetime | None:
        return self.s.scalar(
            select(func.max(EmailTokenModel.created_at)).where(
                EmailTokenModel.user_id == user_id, EmailTokenModel.purpose == purpose.value
            )
        )


class SqlLoginAttemptStore:
    PURGE_AFTER = timedelta(days=1)  # старі записи видаляються під час запису нових — таблиця не розростається

    def __init__(self, s: Session):
        self.s = s

    def record_failure(self, email: str, at: datetime) -> None:
        self.s.execute(delete(LoginAttemptModel).where(LoginAttemptModel.attempted_at < at - self.PURGE_AFTER))
        self.s.add(LoginAttemptModel(email=email, attempted_at=at))
        self.s.flush()

    def failures_since(self, email: str, since: datetime) -> list[datetime]:
        return list(
            self.s.scalars(
                select(LoginAttemptModel.attempted_at)
                .where(LoginAttemptModel.email == email, LoginAttemptModel.attempted_at >= since)
                .order_by(LoginAttemptModel.attempted_at)
            )
        )

    def clear(self, email: str) -> None:
        self.s.execute(delete(LoginAttemptModel).where(LoginAttemptModel.email == email))
