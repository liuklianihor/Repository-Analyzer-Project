from dataclasses import dataclass

from app.domain import metrics
from app.domain.entities import User, utcnow
from app.domain.exceptions import ValidationError
from app.domain.ports import DataStore, HistoryStore, ReportRenderer, RepositoryStore, UnitOfWork
from app.domain.reports import ReportData

from .stats import FilterParams, _StatsBase

MEDIA_TYPES = {"pdf": "application/pdf", "csv": "text/csv; charset=utf-8"}


@dataclass
class ExportedReport:
    content: bytes
    media_type: str
    filename: str


class ExportReport(_StatsBase):
    def __init__(
        self, repos: RepositoryStore, data: DataStore, history: HistoryStore, renderer: ReportRenderer,
        uow: UnitOfWork, inactivity_days: int = 7,
    ):
        super().__init__(repos, data)
        self.history, self.renderer, self.uow, self.inactivity_days = history, renderer, uow, inactivity_days

    def execute(self, user: User, repo_id: int, params: FilterParams, fmt: str) -> ExportedReport:
        fmt = fmt.lower()
        if fmt not in MEDIA_TYPES:
            raise ValidationError("format має бути pdf або csv")
        repo, flt = self._resolve(user, repo_id, params)
        commits = self.data.commit_records(repo_id, flt)
        now = utcnow()
        group_by = "week"
        data = ReportData(
            repository=f"{repo.owner}/{repo.name}",
            filter=flt,
            generated_at=now,
            totals=metrics.calc_totals(commits),
            contributors=metrics.calc_contributor_stats(commits),
            activity=metrics.calc_activity(commits, group_by, flt.date_from, flt.date_to),
            activity_group_by=group_by,
            pull_requests=metrics.calc_pr_stats(self.data.pr_records(repo_id, flt), now),
            alerts=metrics.detect_alerts(commits, flt.date_from, flt.date_to, self.inactivity_days),
        )
        content = self.renderer.render(data, fmt)
        session_id = self.history.add_session(user.id, repo_id, flt)
        self.history.add_report(session_id, fmt.upper())
        self.uow.commit()
        filename = f"{repo.owner}_{repo.name}_{flt.date_from}_{flt.date_to}.{fmt}"
        return ExportedReport(content, MEDIA_TYPES[fmt], filename)
