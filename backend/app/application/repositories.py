import re
from dataclasses import dataclass

from app.domain.entities import RepositoryEntity, SyncJob, User
from app.domain.exceptions import (
    ConflictError, GitHubAuthError, GitHubNotFoundError, NotFoundError, ValidationError,
)
from app.domain.ports import GitHubGatewayFactory, RepositoryStore, TokenCipher, UnitOfWork

from .access import ensure_access

_URL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/(?P<owner>[\w.-]+)/(?P<name>[\w.-]+?)(?:\.git)?/?$"
    r"|^(?P<owner2>[\w.-]+)/(?P<name2>[\w.-]+)$"
)


def parse_repo_url(url: str) -> tuple[str, str]:
    m = _URL_RE.match(url.strip())
    if not m:
        raise ValidationError("Некоректне посилання. Очікується https://github.com/<власник>/<репозиторій>")
    return (m.group("owner") or m.group("owner2")), (m.group("name") or m.group("name2"))


@dataclass
class SyncRequest:
    repository: RepositoryEntity
    job: SyncJob
    token: str | None  # розшифрований токен для фонового завдання; в API не повертається


class ConnectRepository:
    def __init__(self, repos: RepositoryStore, gateways: GitHubGatewayFactory, cipher: TokenCipher, uow: UnitOfWork):
        self.repos, self.gateways, self.cipher, self.uow = repos, gateways, cipher, uow

    def execute(self, user: User, url: str, token: str | None) -> SyncRequest:
        owner, name = parse_repo_url(url)
        token = (token or "").strip() or None
        gateway = self.gateways(token, None)
        try:
            info = gateway.get_repository(owner, name)
        except GitHubNotFoundError:
            raise NotFoundError(
                "Репозиторій не знайдено на GitHub. Якщо він приватний — вкажіть Personal Access Token."
            )
        except GitHubAuthError:
            raise ValidationError("GitHub відхилив токен: він недійсний або не має потрібних прав")
        finally:
            gateway.close()

        repo = self.repos.get_or_create(info.owner, info.name, info.is_private, info.default_branch)
        token_id = None
        if token:
            token_id = self.repos.add_token(user.id, "PAT", self.cipher.encrypt(token), info.scopes or "unknown")
        self.repos.link_user(user.id, repo.id, token_id)
        job = self.repos.active_job(repo.id) or self.repos.create_job(repo.id)
        self.uow.commit()
        return SyncRequest(repo, job, token)


class ListRepositories:
    def __init__(self, repos: RepositoryStore):
        self.repos = repos

    def execute(self, user: User) -> list[RepositoryEntity]:
        return self.repos.list_for_user(user.id)


class DeleteRepository:
    """Прибирає репозиторій зі списку користувача; кеш видаляється, коли він нікому не потрібен."""

    def __init__(self, repos: RepositoryStore, uow: UnitOfWork):
        self.repos, self.uow = repos, uow

    def execute(self, user: User, repo_id: int) -> None:
        ensure_access(self.repos, user, repo_id)
        self.repos.unlink_user(user.id, repo_id)
        if self.repos.count_links(repo_id) == 0:
            self.repos.delete(repo_id)
        self.uow.commit()
