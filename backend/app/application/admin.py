from dataclasses import dataclass
from datetime import datetime

from app.domain.entities import AnalysisSessionInfo, Role, User
from app.domain.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.ports import HistoryStore, TokenCipher, UnitOfWork, UserStore


class ListUsers:
    def __init__(self, users: UserStore):
        self.users = users

    def execute(self) -> list[User]:
        return self.users.list()


class ChangeUserRole:
    def __init__(self, users: UserStore, uow: UnitOfWork):
        self.users, self.uow = users, uow

    def execute(self, admin: User, user_id: int, role: Role) -> User:
        if admin.id == user_id:
            raise ConflictError("Не можна змінити власну роль")
        user = self.users.update(user_id, role=role)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        self.uow.commit()
        return user


class ChangeUserStatus:
    def __init__(self, users: UserStore, uow: UnitOfWork):
        self.users, self.uow = users, uow

    def execute(self, admin: User, user_id: int, is_active: bool) -> User:
        if admin.id == user_id:
            raise ConflictError("Не можна вимкнути власний обліковий запис")
        user = self.users.update(user_id, is_active=is_active)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        self.uow.commit()
        return user


class ListAnalysisHistory:
    def __init__(self, history: HistoryStore):
        self.history = history

    def execute(self, user: User, limit: int = 50) -> list[AnalysisSessionInfo]:
        return self.history.list_for_user(user.id, limit)


@dataclass
class IntegrationInfo:
    client_id: str | None
    has_secret: bool
    updated_at: datetime | None
    updated_by: int | None


class GetIntegration:
    def __init__(self, history: HistoryStore):
        self.history = history

    def execute(self) -> IntegrationInfo:
        s = self.history.get_integration()
        if s is None:
            return IntegrationInfo(None, False, None, None)
        return IntegrationInfo(s.client_id, True, s.updated_at, s.updated_by)  # секрет ніколи не повертається


class UpdateIntegration:
    def __init__(self, history: HistoryStore, cipher: TokenCipher, uow: UnitOfWork):
        self.history, self.cipher, self.uow = history, cipher, uow

    def execute(self, admin: User, client_id: str, client_secret: str) -> IntegrationInfo:
        if not client_id.strip() or not client_secret.strip():
            raise ValidationError("client_id та client_secret обов'язкові")
        s = self.history.save_integration(client_id.strip(), self.cipher.encrypt(client_secret.strip()), admin.id)
        self.uow.commit()
        return IntegrationInfo(s.client_id, True, s.updated_at, s.updated_by)
