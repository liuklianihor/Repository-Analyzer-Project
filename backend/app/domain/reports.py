from dataclasses import dataclass, field
from datetime import datetime

from .entities import AnalysisFilter
from .metrics import ActivityPoint, Alert, ContributorStat, PullRequestStats, Totals


@dataclass
class ReportData:
    repository: str
    filter: AnalysisFilter
    generated_at: datetime
    totals: Totals
    contributors: list[ContributorStat]
    activity: list[ActivityPoint]
    activity_group_by: str
    pull_requests: PullRequestStats
    alerts: list[Alert] = field(default_factory=list)
