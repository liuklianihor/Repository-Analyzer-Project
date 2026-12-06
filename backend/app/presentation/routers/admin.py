from fastapi import APIRouter, Depends

from app.container import UseCases
from app.domain.entities import User
from app.presentation.deps import get_current_user, get_use_cases, require_admin
from app.presentation.schemas import (
    HistoryItemOut, IntegrationIn, IntegrationOut, RoleIn, StatusIn, UserOut,
)

router = APIRouter(tags=["admin & history"])


@router.get("/analysis-history", response_model=list[HistoryItemOut])
def analysis_history(user: User = Depends(get_current_user), uc: UseCases = Depends(get_use_cases)):
    return uc.history.execute(user)


@router.get("/users", response_model=list[UserOut])
def list_users(_: User = Depends(require_admin), uc: UseCases = Depends(get_use_cases)):
    return uc.list_users.execute()


@router.patch("/users/{user_id}/role", response_model=UserOut)
def change_role(user_id: int, body: RoleIn, admin: User = Depends(require_admin),
                uc: UseCases = Depends(get_use_cases)):
    return uc.change_role.execute(admin, user_id, body.role)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def change_status(user_id: int, body: StatusIn, admin: User = Depends(require_admin),
                  uc: UseCases = Depends(get_use_cases)):
    return uc.change_status.execute(admin, user_id, body.is_active)
