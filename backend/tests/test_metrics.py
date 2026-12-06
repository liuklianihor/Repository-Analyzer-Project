from datetime import date, datetime

import pytest

from app.domain import metrics
from app.domain.entities import CommitRecord, PRState, PullRequestRecord


def c(login, day, hour=12, add=10, dele=2):
    return CommitRecord(f"{login}{day}{hour}", login, datetime(2024, 1, day, hour), add, dele)


def test_totals_and_contributor_shares():
    commits = [c("alice", 1), c("alice", 2), c("alice", 2, 15), c("bob", 3)]
    t = metrics.calc_totals(commits)
    assert (t.commits, t.additions, t.deletions, t.contributors, t.active_days) == (4, 40, 8, 2, 3)
    stats = metrics.calc_contributor_stats(commits)
    assert stats[0].contributor == "alice" and stats[0].share == 75.0 and stats[0].churn == 36
    assert stats[1].share == 25.0


def test_empty_inputs_do_not_crash():
    assert metrics.calc_totals([]).commits == 0
    assert metrics.calc_contributor_stats([]) == []
    assert metrics.calc_heatmap([]).max_value == 0


def test_activity_fills_gaps_by_day_week_month():
    commits = [c("a", 1), c("a", 3)]
    days = metrics.calc_activity(commits, "day", date(2024, 1, 1), date(2024, 1, 4))
    assert [p.commits for p in days] == [1, 0, 1, 0]
    weeks = metrics.calc_activity(commits, "week", date(2024, 1, 1), date(2024, 1, 20))
    assert [p.period for p in weeks] == [date(2024, 1, 1), date(2024, 1, 8), date(2024, 1, 15)]
    assert weeks[0].commits == 2
    months = metrics.calc_activity(commits, "month", date(2023, 12, 15), date(2024, 2, 1))
    assert [(p.period, p.commits) for p in months] == [
        (date(2023, 12, 1), 0), (date(2024, 1, 1), 2), (date(2024, 2, 1), 0)]
    with pytest.raises(ValueError):
        metrics.calc_activity(commits, "year", date(2024, 1, 1), date(2024, 1, 2))


def test_heatmap_weekday_hour():
    # 2024-01-01 — понеділок
    h = metrics.calc_heatmap([c("a", 1, 9), c("a", 1, 9), c("a", 2, 23)])
    assert h.matrix[0][9] == 2 and h.matrix[1][23] == 1 and h.max_value == 2 and h.total == 3


def test_pr_stats():
    now = datetime(2024, 2, 1)
    prs = [
        PullRequestRecord(1, "a", "x", PRState.MERGED, datetime(2024, 1, 1), datetime(2024, 1, 1, 10)),
        PullRequestRecord(2, "b", "x", PRState.MERGED, datetime(2024, 1, 2), datetime(2024, 1, 2, 20)),
        PullRequestRecord(3, "c", "y", PRState.OPEN, datetime(2024, 1, 10)),
        PullRequestRecord(4, "d", "y", PRState.CLOSED, datetime(2024, 1, 11), closed_at=datetime(2024, 1, 12)),
    ]
    s = metrics.calc_pr_stats(prs, now)
    assert (s.total, s.merged, s.open, s.closed_unmerged, s.merge_rate) == (4, 2, 1, 1, 50.0)
    assert s.avg_hours_to_merge == 15.0 and s.median_hours_to_merge == 15.0
    assert [p.number for p in s.stale_open] == [3] and s.stale_open[0].age_days == 22.0
    assert metrics.calc_pr_stats([], now).avg_hours_to_merge is None


def test_gini():
    assert metrics.gini([5, 5, 5]) == 0.0
    assert metrics.gini([0, 0, 10]) > 0.6


def test_alerts_inactivity_inactive_contributor_and_imbalance():
    commits = [c("alice", 1)] * 1 + [c("alice", d) for d in (2, 3, 4, 5, 6, 7, 8)] + [c("bob", 1, 9)]
    alerts = metrics.detect_alerts(commits, date(2024, 1, 1), date(2024, 2, 1), inactivity_days=7)
    codes = [a.code for a in alerts]
    assert "INACTIVITY_PERIOD" in codes          # 8 січня -> 1 лютого
    assert "CONTRIBUTOR_INACTIVE" in codes       # bob давно мовчить
    assert "WORKLOAD_IMBALANCE" in codes         # alice ~ 89%


def test_alerts_no_commits():
    assert metrics.detect_alerts([], date(2024, 1, 1), date(2024, 1, 31))[0].code == "NO_ACTIVITY"


def test_alerts_healthy_team_has_none():
    commits = [c(n, d) for d in range(1, 15) for n in ("a", "b")]
    assert metrics.detect_alerts(commits, date(2024, 1, 1), date(2024, 1, 14)) == []
