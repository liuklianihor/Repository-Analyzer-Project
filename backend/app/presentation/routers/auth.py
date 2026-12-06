from fastapi import APIRouter, BackgroundTasks, Depends, Request

from app.container import Container, UseCases
from app.domain.entities import User
from app.presentation.deps import get_container, get_current_user, get_use_cases
from app.presentation.schemas import (
    CaptchaConfigOut, EmailIn, LoginIn, MessageOut, RegisterIn, ResetPasswordIn, TokenIn, TokenOut, UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Однакова відповідь незалежно від того, чи існує e-mail, — щоб не розкривати зареєстровані адреси.
GENERIC_SENT = "Якщо обліковий запис із такою адресою існує, ми надіслали на неї лист."


def _client_ip(request: Request) -> str | None:
    return request.headers.get("x-real-ip") or (request.client.host if request.client else None)


@router.get("/captcha-config", response_model=CaptchaConfigOut)
def captcha_config(container: Container = Depends(get_container)):
    """Фронтенд бере звідси публічний ключ reCAPTCHA (і чи потрібна вона взагалі)."""
    s = container.settings
    return {"enabled": bool(s.recaptcha_secret_key), "site_key": s.recaptcha_site_key or None}


@router.post("/register", response_model=UserOut, status_code=201)
def register(
    body: RegisterIn, request: Request, background: BackgroundTasks,
    uc: UseCases = Depends(get_use_cases), container: Container = Depends(get_container),
):
    user, mail = uc.register.execute(body.email, body.name, body.password, body.captcha_token, _client_ip(request))
    if mail:
        background.add_task(container.mailer.send, mail)  # SMTP може бути повільним — не тримаємо відповідь
    return user


@router.post("/activate", response_model=MessageOut)
def activate(body: TokenIn, uc: UseCases = Depends(get_use_cases)):
    uc.activate.execute(body.token)
    return {"message": "Обліковий запис активовано. Тепер можна увійти."}


@router.post("/resend-activation", response_model=MessageOut, status_code=202)
def resend_activation(
    body: EmailIn, background: BackgroundTasks,
    uc: UseCases = Depends(get_use_cases), container: Container = Depends(get_container),
):
    mail = uc.resend_activation.execute(body.email)
    if mail:
        background.add_task(container.mailer.send, mail)
    return {"message": GENERIC_SENT}


@router.post("/forgot-password", response_model=MessageOut, status_code=202)
def forgot_password(
    body: EmailIn, background: BackgroundTasks,
    uc: UseCases = Depends(get_use_cases), container: Container = Depends(get_container),
):
    mail = uc.request_reset.execute(body.email)
    if mail:
        background.add_task(container.mailer.send, mail)
    return {"message": GENERIC_SENT}


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetPasswordIn, uc: UseCases = Depends(get_use_cases)):
    uc.reset_password.execute(body.token, body.password)
    return {"message": "Пароль змінено. Увійдіть із новим паролем."}


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, uc: UseCases = Depends(get_use_cases)):
    user, token = uc.login.execute(body.email, body.password)
    return {"access_token": token, "user": user}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
