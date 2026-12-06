from datetime import date
from typing import Iterator

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.stats import FilterParams
from app.container import Container, UseCases
from app.domain.entities import Role, User
from app.domain.exceptions import AccessDeniedError, AuthenticationError

bearer = HTTPBearer(auto_error=False)


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_session(container: Container = Depends(get_container)) -> Iterator[Session]:
    with container.session_factory() as session:
        yield session


def get_use_cases(container: Container = Depends(get_container), session: Session = Depends(get_session)) -> UseCases:
    return UseCases(container, session)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer), uc: UseCases = Depends(get_use_cases)
) -> User:
    if creds is None:
        raise AuthenticationError("Потрібна автентифікація (заголовок Authorization: Bearer <token>)")
    return uc.authenticate.execute(creds.credentials)


def require_roles(*roles: Role):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AccessDeniedError("Недостатньо прав для цієї дії")
        return user

    return checker


require_admin = require_roles(Role.ADMIN)
require_manager = require_roles(Role.ADMIN, Role.MANAGER)


def filter_params(
    date_from: date | None = Query(None, alias="from", description="Початок періоду (YYYY-MM-DD)"),
    date_to: date | None = Query(None, alias="to", description="Кінець періоду (YYYY-MM-DD)"),
    branch: str | None = Query(None),
    contributor: str | None = Query(None, description="GitHub-логін учасника"),
) -> FilterParams:
    return FilterParams(date_from, date_to, branch, contributor)
