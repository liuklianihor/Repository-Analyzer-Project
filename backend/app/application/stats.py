from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.domain import metrics
from app.domain.entities import AnalysisFilter, CommitItem, RepositoryEntity, User, utcnow
from app.domain.exceptions import ValidationError
from app.domain.ports import DataStore, HistoryStore, RepositoryStore, UnitOfWork

from .access import ensure_access


@dataclass
class FilterParams:
    date_from: date | None = None
    date_to: date | None = None
    branch: str | None = None
    contributor: str | None = None


class _StatsBase:
    def __init__(self, repos: RepositoryStore, data: DataStore):
        self.repos, self.data = repos, data

    def _resolve(self, user: User, repo_id: int, p: FilterParams) -> tuple[RepositoryEntity, AnalysisFilter]:
        repo = ensure_access(self.repos, user, repo_id)
        rng = self.data.date_range(repo_id)
        today = utcnow().date()
        date_to = p.date_to or today
        date_from = p.date_from or (rng[0] if rng else date_to - timedelta(days=90))
        if date_from > date_to:
            raise ValidationError("Початок періоду не може бути пізніше за його кінець")
        return repo, AnalysisFilter(date_from, date_to, p.branch or None, p.contributor or None)


@dataclass
class SummaryResult:
    repository: RepositoryEntity
    date_from: date
    date_to: date
    totals: metrics.Totals
    session_id: int


class GetSummary(_StatsBase):
    """Відкриття дашборду = новий запис в історії аналізів (ФВ-19)."""

    def __init__(self, repos, data, history: HistoryStore, uow: UnitOfWork):
        super().__init__(repos, data)
        self.history, self.uow = history, uow

    def execute(self, user: User, repo_id: int, params: FilterParams) -> SummaryResult:
        repo, flt = self._resolve(user, repo_id, params)
        totals = metrics.calc_totals(self.data.commit_records(repo_id, flt))
        session_id = self.history.add_session(user.id, repo_id, flt)
        self.uow.commit()
        return SummaryResult(repo, flt.date_from, flt.date_to, totals, session_id)


class GetContributorStats(_StatsBase):
    def execute(self, user: User, repo_id: int, params: FilterParams) -> list[metrics.ContributorStat]:
        _, flt = self._resolve(user, repo_id, params)
        return metrics.calc_contributor_stats(self.data.commit_records(repo_id, flt))


class GetActivity(_StatsBase):
    def execute(self, user: User, repo_id: int, params: FilterParams, group_by: str) -> list[metrics.ActivityPoint]:
        if group_by not in metrics.GROUP_BY:
            raise ValidationError(f"group_by має бути одним із: {', '.join(metrics.GROUP_BY)}")
        _, flt = self._resolve(user, repo_id, params)
        return metrics.calc_activity(self.data.commit_records(repo_id, flt), group_by, flt.date_from, flt.date_to)


class GetHeatmap(_StatsBase):
    def execute(self, user: User, repo_id: int, params: FilterParams) -> metrics.Heatmap:
        _, flt = self._resolve(user, repo_id, params)
        return metrics.calc_heatmap(self.data.commit_records(repo_id, flt))


class GetPullRequestStats(_StatsBase):
    def execute(self, user: User, repo_id: int, params: FilterParams) -> metrics.PullRequestStats:
        _, flt = self._resolve(user, repo_id, params)
        return metrics.calc_pr_stats(self.data.pr_records(repo_id, flt), utcnow())


class GetAlerts(_StatsBase):
    def __init__(self, repos, data, inactivity_days: int = 7):
        super().__init__(repos, data)
        self.inactivity_days = inactivity_days

    def execute(self, user: User, repo_id: int, params: FilterParams) -> list[metrics.Alert]:
        _, flt = self._resolve(user, repo_id, params)
        commits = self.data.commit_records(repo_id, flt)
        return metrics.detect_alerts(commits, flt.date_from, flt.date_to, self.inactivity_days)


@dataclass
class CommitPage:
    items: list[CommitItem]
    total: int
    limit: int
    offset: int


class ListCommits(_StatsBase):
    """Список окремих комітів (таблиця commits) із фільтрами та пагінацією."""

    def execute(self, user: User, repo_id: int, params: FilterParams, limit: int, offset: int) -> CommitPage:
        if not 1 <= limit <= 200 or offset < 0:
            raise ValidationError("limit має бути в межах 1..200, offset — не менше 0")
        _, flt = self._resolve(user, repo_id, params)
        items, total = self.data.list_commits(repo_id, flt, limit, offset)
        return CommitPage(items, total, limit, offset)


@dataclass
class FilterOptions:
    branches: list[str]
    contributors: list[tuple[str, int]]
    first_commit_date: date | None
    last_commit_date: date | None


class GetFilterOptions(_StatsBase):
    """Значення для випадних списків фільтрів на фронтенді."""

    def execute(self, user: User, repo_id: int) -> FilterOptions:
        ensure_access(self.repos, user, repo_id)
        rng = self.data.date_range(repo_id)
        return FilterOptions(
            branches=self.data.list_branches(repo_id),
            contributors=self.data.list_contributors(repo_id),
            first_commit_date=rng[0] if rng else None,
            last_commit_date=rng[1] if rng else None,
        )


# ---------- Порівняння (ФВ-17) ----------
@dataclass
class ComparisonSide:
    label: str
    date_from: date
    date_to: date
    contributor: str | None
    totals: metrics.Totals
    pull_requests: metrics.PullRequestStats


@dataclass
class ComparisonDelta:
    commits: int
    additions: int
    deletions: int
    prs_merged: int


@dataclass
class ComparisonResult:
    mode: str
    a: ComparisonSide
    b: ComparisonSide
    delta: ComparisonDelta  # b мінус a


class CompareStats(_StatsBase):
    def execute(
        self, user: User, repo_id: int, mode: str, base: FilterParams,
        a_contributor: str | None = None, b_contributor: str | None = None,
        a_period: tuple[date | None, date | None] = (None, None),
        b_period: tuple[date | None, date | None] = (None, None),
    ) -> ComparisonResult:
        if mode == "contributors":
            if not a_contributor or not b_contributor:
                raise ValidationError("Для порівняння учасників потрібні параметри a та b (логіни)")
            fa = FilterParams(base.date_from, base.date_to, base.branch, a_contributor)
            fb = FilterParams(base.date_from, base.date_to, base.branch, b_contributor)
            la, lb = a_contributor, b_contributor
        elif mode == "periods":
            if not all([*a_period, *b_period]):
                raise ValidationError("Для порівняння періодів потрібні a_from, a_to, b_from, b_to")
            fa = FilterParams(a_period[0], a_period[1], base.branch, base.contributor)
            fb = FilterParams(b_period[0], b_period[1], base.branch, base.contributor)
            la = f"{a_period[0]} — {a_period[1]}"
            lb = f"{b_period[0]} — {b_period[1]}"
        else:
            raise ValidationError("mode має бути contributors або periods")
        a, b = self._side(user, repo_id, fa, la), self._side(user, repo_id, fb, lb)
        delta = ComparisonDelta(
            commits=b.totals.commits - a.totals.commits,
            additions=b.totals.additions - a.totals.additions,
            deletions=b.totals.deletions - a.totals.deletions,
            prs_merged=b.pull_requests.merged - a.pull_requests.merged,
        )
        return ComparisonResult(mode, a, b, delta)

    def _side(self, user: User, repo_id: int, p: FilterParams, label: str) -> ComparisonSide:
        _, flt = self._resolve(user, repo_id, p)
        return ComparisonSide(
            label=label, date_from=flt.date_from, date_to=flt.date_to, contributor=flt.contributor,
            totals=metrics.calc_totals(self.data.commit_records(repo_id, flt)),
            pull_requests=metrics.calc_pr_stats(self.data.pr_records(repo_id, flt), utcnow()),
        )
