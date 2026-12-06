from datetime import date

from fastapi import APIRouter, Depends, Query, Response

from app.application.stats import FilterParams
from app.container import UseCases
from app.domain.entities import User
from app.presentation.deps import filter_params, get_current_user, get_use_cases, require_manager
from app.presentation.schemas import (
    ActivityPointOut, AlertOut, CommitPageOut, ComparisonOut, ContributorStatOut, HeatmapOut, PullRequestStatsOut, SummaryOut,
)

router = APIRouter(prefix="/repositories/{repo_id}", tags=["statistics"])


@router.get("/stats/summary", response_model=SummaryOut)
def summary(repo_id: int, p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
            uc: UseCases = Depends(get_use_cases)):
    return uc.summary.execute(user, repo_id, p)


@router.get("/commits", response_model=CommitPageOut)
def commits(repo_id: int, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
            p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
            uc: UseCases = Depends(get_use_cases)):
    """Окремі коміти (новіші першими): sha, автор, повідомлення, дата, +/− рядків."""
    return uc.commits.execute(user, repo_id, p, limit, offset)


@router.get("/stats/contributors", response_model=list[ContributorStatOut])
def contributors(repo_id: int, p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
                 uc: UseCases = Depends(get_use_cases)):
    return uc.contributor_stats.execute(user, repo_id, p)


@router.get("/stats/activity", response_model=list[ActivityPointOut])
def activity(repo_id: int, group_by: str = Query("day", pattern="^(day|week|month)$"),
             p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
             uc: UseCases = Depends(get_use_cases)):
    return uc.activity.execute(user, repo_id, p, group_by)


@router.get("/stats/heatmap", response_model=HeatmapOut)
def heatmap(repo_id: int, p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
            uc: UseCases = Depends(get_use_cases)):
    return uc.heatmap.execute(user, repo_id, p)


@router.get("/stats/pull-requests", response_model=PullRequestStatsOut)
def pull_requests(repo_id: int, p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
                  uc: UseCases = Depends(get_use_cases)):
    return uc.pr_stats.execute(user, repo_id, p)


@router.get("/stats/alerts", response_model=list[AlertOut])
def alerts(repo_id: int, p: FilterParams = Depends(filter_params), user: User = Depends(get_current_user),
           uc: UseCases = Depends(get_use_cases)):
    return uc.alerts.execute(user, repo_id, p)


@router.get("/compare", response_model=ComparisonOut)
def compare(
    repo_id: int,
    mode: str = Query(..., pattern="^(contributors|periods)$"),
    a: str | None = Query(None, description="mode=contributors: логін першого учасника"),
    b: str | None = Query(None, description="mode=contributors: логін другого учасника"),
    a_from: date | None = None, a_to: date | None = None,
    b_from: date | None = None, b_to: date | None = None,
    p: FilterParams = Depends(filter_params),
    user: User = Depends(require_manager), uc: UseCases = Depends(get_use_cases),
):
    return uc.compare.execute(user, repo_id, mode, p, a, b, (a_from, a_to), (b_from, b_to))


@router.get("/export")
def export(repo_id: int, format: str = Query("pdf", pattern="^(pdf|csv)$"),
           p: FilterParams = Depends(filter_params), user: User = Depends(require_manager),
           uc: UseCases = Depends(get_use_cases)):
    report = uc.export.execute(user, repo_id, p, format)
    return Response(
        content=report.content, media_type=report.media_type,
        headers={"Content-Disposition": f'attachment; filename="{report.filename}"'},
    )
