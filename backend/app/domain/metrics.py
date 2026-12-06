"""Чисті обчислення метрик."""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from statistics import median

from .entities import CommitRecord, PRState, PullRequestRecord

GROUP_BY = ("day", "week", "month")


@dataclass(frozen=True)
class Totals:
    commits: int
    additions: int
    deletions: int
    contributors: int
    active_days: int


@dataclass(frozen=True)
class ContributorStat:
    contributor: str
    commits: int
    share: float  # відсоток від усіх комітів, 0..100
    additions: int
    deletions: int
    churn: int  # additions + deletions


@dataclass(frozen=True)
class ActivityPoint:
    period: date
    commits: int
    additions: int
    deletions: int


@dataclass(frozen=True)
class Heatmap:
    matrix: list[list[int]]  # [день тижня 0=Пн..6=Нд][година 0..23]
    max_value: int
    total: int


@dataclass(frozen=True)
class StalePullRequest:
    number: int
    title: str
    author: str
    age_days: float


@dataclass(frozen=True)
class PullRequestStats:
    total: int
    merged: int
    open: int
    closed_unmerged: int
    merge_rate: float  # відсоток злитих від усіх
    avg_hours_to_merge: float | None
    median_hours_to_merge: float | None
    stale_open: list[StalePullRequest] = field(default_factory=list)


@dataclass(frozen=True)
class Alert:
    code: str  # NO_ACTIVITY | INACTIVITY_PERIOD | CONTRIBUTOR_INACTIVE | WORKLOAD_IMBALANCE
    severity: str  # info | warning | critical
    message: str
    details: dict = field(default_factory=dict)


def calc_totals(commits: list[CommitRecord]) -> Totals:
    return Totals(
        commits=len(commits),
        additions=sum(c.additions for c in commits),
        deletions=sum(c.deletions for c in commits),
        contributors=len({c.contributor for c in commits}),
        active_days=len({c.authored_at.date() for c in commits}),
    )


def calc_contributor_stats(commits: list[CommitRecord]) -> list[ContributorStat]:
    acc: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for c in commits:
        a = acc[c.contributor]
        a[0] += 1
        a[1] += c.additions
        a[2] += c.deletions
    total = len(commits)
    stats = [
        ContributorStat(
            contributor=name,
            commits=n,
            share=round(n / total * 100, 2) if total else 0.0,
            additions=add,
            deletions=dele,
            churn=add + dele,
        )
        for name, (n, add, dele) in acc.items()
    ]
    return sorted(stats, key=lambda s: (-s.commits, s.contributor))


def _bucket(d: date, group_by: str) -> date:
    if group_by == "day":
        return d
    if group_by == "week":
        return d - timedelta(days=d.weekday())
    return d.replace(day=1)


def _next_bucket(d: date, group_by: str) -> date:
    if group_by == "day":
        return d + timedelta(days=1)
    if group_by == "week":
        return d + timedelta(days=7)
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def calc_activity(
    commits: list[CommitRecord], group_by: str, date_from: date, date_to: date
) -> list[ActivityPoint]:
    """Динаміка комітів; порожні періоди заповнюються нулями, щоб графік був безперервним."""
    if group_by not in GROUP_BY:
        raise ValueError(f"group_by має бути одним із {GROUP_BY}")
    buckets: dict[date, list[int]] = defaultdict(lambda: [0, 0, 0])
    for c in commits:
        b = buckets[_bucket(c.authored_at.date(), group_by)]
        b[0] += 1
        b[1] += c.additions
        b[2] += c.deletions
    points: list[ActivityPoint] = []
    cur, end = _bucket(date_from, group_by), _bucket(date_to, group_by)
    while cur <= end:
        n, add, dele = buckets.get(cur, [0, 0, 0])
        points.append(ActivityPoint(cur, n, add, dele))
        cur = _next_bucket(cur, group_by)
    return points


def calc_heatmap(commits: list[CommitRecord]) -> Heatmap:
    matrix = [[0] * 24 for _ in range(7)]
    for c in commits:
        matrix[c.authored_at.weekday()][c.authored_at.hour] += 1
    return Heatmap(matrix=matrix, max_value=max((max(r) for r in matrix), default=0), total=len(commits))


def calc_pr_stats(
    prs: list[PullRequestRecord], now: datetime, stale_days: int = 7, stale_limit: int = 5
) -> PullRequestStats:
    merged = [p for p in prs if p.state == PRState.MERGED and p.merged_at]
    open_prs = [p for p in prs if p.state == PRState.OPEN]
    closed = [p for p in prs if p.state == PRState.CLOSED]
    hours = [(p.merged_at - p.created_at).total_seconds() / 3600 for p in merged]
    stale = sorted(
        (
            StalePullRequest(p.number, p.title, p.author, round((now - p.created_at).total_seconds() / 86400, 1))
            for p in open_prs
            if (now - p.created_at) > timedelta(days=stale_days)
        ),
        key=lambda s: -s.age_days,
    )[:stale_limit]
    total = len(prs)
    return PullRequestStats(
        total=total,
        merged=len(merged),
        open=len(open_prs),
        closed_unmerged=len(closed),
        merge_rate=round(len(merged) / total * 100, 2) if total else 0.0,
        avg_hours_to_merge=round(sum(hours) / len(hours), 2) if hours else None,
        median_hours_to_merge=round(median(hours), 2) if hours else None,
        stale_open=stale,
    )


def gini(values: list[int]) -> float:
    """Коефіцієнт Джині: 0 — рівномірно, до 1 — весь внесок в одного."""
    vals = sorted(values)
    n, total = len(vals), sum(vals)
    if n == 0 or total == 0:
        return 0.0
    weighted = sum((i + 1) * v for i, v in enumerate(vals))
    return round((2 * weighted) / (n * total) - (n + 1) / n, 4)


def detect_alerts(
    commits: list[CommitRecord],
    date_from: date,
    date_to: date,
    inactivity_days: int = 7,
    gini_threshold: float = 0.5,
    top_share_threshold: float = 60.0,
) -> list[Alert]:
    alerts: list[Alert] = []
    if not commits:
        return [Alert("NO_ACTIVITY", "warning", "У вибраному періоді коміти відсутні.")]

    # 1. Періоди неактивності всієї команди (включно з «хвостом» до кінця періоду)
    days = sorted({c.authored_at.date() for c in commits})
    points = sorted({date_from, date_to, *days})
    gaps = []
    for a, b in zip(points, points[1:]):
        length = (b - a).days
        if length > inactivity_days:
            gaps.append((length, a, b))
    for length, a, b in sorted(gaps, reverse=True)[:10]:
        severity = "critical" if length >= inactivity_days * 3 else "warning"
        alerts.append(
            Alert(
                "INACTIVITY_PERIOD",
                severity,
                f"Немає активності {length} дн. (з {a.isoformat()} по {b.isoformat()}).",
                {"from": a.isoformat(), "to": b.isoformat(), "days": length},
            )
        )

    # 2. Неактивні учасники
    last_seen: dict[str, date] = {}
    for c in commits:
        d = c.authored_at.date()
        if c.contributor not in last_seen or d > last_seen[c.contributor]:
            last_seen[c.contributor] = d
    for name, last in sorted(last_seen.items()):
        idle = (date_to - last).days
        if idle >= inactivity_days * 2:
            alerts.append(
                Alert(
                    "CONTRIBUTOR_INACTIVE",
                    "warning",
                    f"Учасник {name} не робив комітів {idle} дн. (останній — {last.isoformat()}).",
                    {"contributor": name, "last_commit": last.isoformat(), "idle_days": idle},
                )
            )

    # 3. Нерівномірність внеску
    stats = calc_contributor_stats(commits)
    if len(stats) >= 2:
        g = gini([s.commits for s in stats])
        top = stats[0]
        if g >= gini_threshold or top.share >= top_share_threshold:
            alerts.append(
                Alert(
                    "WORKLOAD_IMBALANCE",
                    "warning" if g < 0.7 else "critical",
                    f"Нерівномірний розподіл внеску: {top.contributor} має {top.share}% комітів "
                    f"(коефіцієнт Джині {g}).",
                    {"gini": g, "top_contributor": top.contributor, "top_share": top.share},
                )
            )
    return alerts
