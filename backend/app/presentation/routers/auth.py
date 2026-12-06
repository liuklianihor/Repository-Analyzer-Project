from fastapi import APIRouter, Depends

from app.container import UseCases
from app.domain.entities import User
from app.presentation.deps import get_current_user, get_use_cases
from app.presentation.schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, uc: UseCases = Depends(get_use_cases)):
    return uc.register.execute(body.email, body.name, body.password)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, uc: UseCases = Depends(get_use_cases)):
    user, token = uc.login.execute(body.email, body.password)
    return {"access_token": token, "user": user}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
