from fastapi import APIRouter, BackgroundTasks, Depends, Response

from app.container import Container, UseCases, run_sync_job
from app.domain.entities import User
from app.presentation.deps import get_container, get_current_user, get_use_cases
from app.presentation.schemas import ConnectIn, ConnectOut, FilterOptionsOut, RepositoryOut, SyncStatusOut

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", response_model=ConnectOut, status_code=202)
def connect_repository(
    body: ConnectIn, background: BackgroundTasks, user: User = Depends(get_current_user),
    uc: UseCases = Depends(get_use_cases), container: Container = Depends(get_container),
):
    """Підключає репозиторій і одразу запускає фонове завантаження даних."""
    req = uc.connect_repository.execute(user, body.url, body.token)
    background.add_task(run_sync_job, container, req.job.id, req.repository.id, req.token)
    return {"repository": req.repository, "sync_job": req.job}


@router.get("", response_model=list[RepositoryOut])
def list_repositories(user: User = Depends(get_current_user), uc: UseCases = Depends(get_use_cases)):
    return uc.list_repositories.execute(user)


@router.delete("/{repo_id}", status_code=204)
def delete_repository(repo_id: int, user: User = Depends(get_current_user), uc: UseCases = Depends(get_use_cases)):
    uc.delete_repository.execute(user, repo_id)
    return Response(status_code=204)


@router.post("/{repo_id}/sync", response_model=ConnectOut, status_code=202)
def start_sync(
    repo_id: int, background: BackgroundTasks, user: User = Depends(get_current_user),
    uc: UseCases = Depends(get_use_cases), container: Container = Depends(get_container),
):
    req = uc.start_sync.execute(user, repo_id)
    background.add_task(run_sync_job, container, req.job.id, req.repository.id, req.token)
    return {"repository": req.repository, "sync_job": req.job}


@router.get("/{repo_id}/sync-status", response_model=SyncStatusOut)
def sync_status(repo_id: int, user: User = Depends(get_current_user), uc: UseCases = Depends(get_use_cases)):
    return uc.sync_status.execute(user, repo_id)


@router.get("/{repo_id}/filters", response_model=FilterOptionsOut)
def filter_options(repo_id: int, user: User = Depends(get_current_user), uc: UseCases = Depends(get_use_cases)):
    opts = uc.filter_options.execute(user, repo_id)
    return {
        "branches": opts.branches,
        "contributors": [{"login": login, "commits": n} for login, n in opts.contributors],
        "first_commit_date": opts.first_commit_date,
        "last_commit_date": opts.last_commit_date,
    }
