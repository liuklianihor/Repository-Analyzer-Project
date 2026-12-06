import logging
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.domain.entities import SyncJob, SyncStatus, User, utcnow
from app.domain.exceptions import ConflictError, DomainError, RateLimitExceededError
from app.domain.ports import DataStore, GitHubGatewayFactory, RepositoryStore, TokenCipher, UnitOfWork

from .access import ensure_access
from .repositories import SyncRequest

log = logging.getLogger(__name__)


class StartSync:
    def __init__(self, repos: RepositoryStore, cipher: TokenCipher, uow: UnitOfWork):
        self.repos, self.cipher, self.uow = repos, cipher, uow

    def execute(self, user: User, repo_id: int) -> SyncRequest:
        repo = ensure_access(self.repos, user, repo_id)
        if self.repos.active_job(repo_id):
            raise ConflictError("Оновлення даних для цього репозиторію вже виконується")
        token_id = self.repos.get_link_token_id(user.id, repo_id)
        encrypted = self.repos.get_encrypted_token(token_id) if token_id else None
        token = self.cipher.decrypt(encrypted) if encrypted else None
        job = self.repos.create_job(repo_id)
        self.uow.commit()
        return SyncRequest(repo, job, token)


@dataclass
class SyncStatusInfo:
    repository_id: int
    last_synced_at: datetime | None
    job: SyncJob | None


class GetSyncStatus:
    def __init__(self, repos: RepositoryStore):
        self.repos = repos

    def execute(self, user: User, repo_id: int) -> SyncStatusInfo:
        repo = ensure_access(self.repos, user, repo_id)
        return SyncStatusInfo(repo.id, repo.last_synced_at, self.repos.latest_job(repo_id))


class RunSync:
    """Фонове завантаження даних з GitHub. Інкрементальне: тягне лише нове з моменту останньої синхронізації."""

    OVERLAP = timedelta(days=1)  # запас, щоб не втратити коміти, запушені із запізненням

    def __init__(self, repos: RepositoryStore, data: DataStore, gateways: GitHubGatewayFactory, uow: UnitOfWork):
        self.repos, self.data, self.gateways, self.uow = repos, data, gateways, uow
        self._loaded = 0

    def execute(self, job_id: int, repo_id: int, token: str | None) -> None:
        repo = self.repos.get(repo_id)
        if repo is None:
            return
        started = utcnow()
        self._loaded = 0
        gateway = self.gateways(token, lambda reset_at: self._on_rate_limit(job_id, reset_at))
        try:
            info = gateway.get_repository(repo.owner, repo.name)
            self.repos.get_or_create(info.owner, info.name, info.is_private, info.default_branch)
            since = repo.last_synced_at - self.OVERLAP if repo.last_synced_at else None

            branches = self.data.upsert_branches(repo_id, gateway.list_branches(repo.owner, repo.name))
            self.uow.commit()

            for branch, (branch_id, is_new) in branches.items():
                branch_since = None if is_new else since
                for page in gateway.iter_commit_pages(repo.owner, repo.name, branch, branch_since):
                    page = list({c.sha: c for c in page}.values())
                    known = self.data.existing_shas(repo_id, [c.sha for c in page])
                    full = []
                    for c in page:
                        if c.sha in known:
                            full.append(c)
                        else:
                            add, dele = gateway.get_commit_stats(repo.owner, repo.name, c.sha)
                            full.append(replace(c, additions=add, deletions=dele))
                    self._loaded += self.data.save_commits(repo_id, branch_id, full)
                    self._progress(job_id)

            branch_ids = {name: bid for name, (bid, _) in branches.items()}
            for page in gateway.iter_pull_request_pages(repo.owner, repo.name, since):
                self._loaded += self.data.save_pull_requests(repo_id, page, branch_ids)
                self._progress(job_id)

            self.repos.mark_synced(repo_id, started)
            self.repos.update_job(
                job_id, status=SyncStatus.DONE, items_loaded=self._loaded, finished_at=utcnow(),
                rate_limit_reset_at=None, error_message=None,
            )
            self.uow.commit()
        except RateLimitExceededError as e:
            self._fail(job_id, str(e), e.reset_at)
        except DomainError as e:
            self._fail(job_id, e.message or str(e))
        except Exception:  # noqa: BLE001 — фонове завдання не повинно падати мовчки
            log.exception("Sync job %s failed", job_id)
            self._fail(job_id, "Внутрішня помилка під час синхронізації")
        finally:
            gateway.close()

    def _progress(self, job_id: int) -> None:
        self.repos.update_job(job_id, status=SyncStatus.RUNNING, items_loaded=self._loaded, rate_limit_reset_at=None)
        self.uow.commit()

    def _on_rate_limit(self, job_id: int, reset_at: datetime) -> None:
        self.repos.update_job(
            job_id, status=SyncStatus.WAITING_RATE_LIMIT, rate_limit_reset_at=reset_at, items_loaded=self._loaded
        )
        self.uow.commit()

    def _fail(self, job_id: int, message: str, reset_at: datetime | None = None) -> None:
        self.uow.rollback()
        self.repos.update_job(
            job_id, status=SyncStatus.FAILED, finished_at=utcnow(), error_message=message,
            rate_limit_reset_at=reset_at, items_loaded=self._loaded,
        )
        self.uow.commit()
