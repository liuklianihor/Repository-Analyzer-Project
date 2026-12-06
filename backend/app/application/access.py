from app.domain.entities import RepositoryEntity, User
from app.domain.exceptions import NotFoundError
from app.domain.ports import RepositoryStore


def ensure_access(repos: RepositoryStore, user: User, repo_id: int) -> RepositoryEntity:
    """Користувач бачить лише свої репозиторії. Для чужих — 404."""
    repo = repos.get(repo_id)
    if repo is None or not repos.user_has_access(user.id, repo_id):
        raise NotFoundError("Репозиторій не знайдено")
    return repo
