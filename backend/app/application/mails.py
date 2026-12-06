"""Тексти листів і побудова посилань."""
from dataclasses import dataclass
from urllib.parse import quote

from app.domain.entities import Mail

APP_NAME = "Repository Analyzer"


@dataclass(frozen=True)
class MailPolicy:
    frontend_url: str
    activation_minutes: int
    reset_minutes: int
    cooldown_seconds: int


def human_duration(minutes: int) -> str:
    if minutes % 1440 == 0:
        return f"{minutes // 1440} д."
    if minutes % 60 == 0:
        return f"{minutes // 60} год."
    return f"{minutes} хв."


def build_link(frontend_url: str, path: str, token: str) -> str:
    return f"{frontend_url.rstrip('/')}/{path}?token={quote(token)}"


def activation_mail(to: str, name: str, link: str, minutes: int) -> Mail:
    return Mail(
        to=to,
        subject="Активація облікового запису",
        body=(
            f"Вітаємо, {name}!\n\n"
            f"Щоб активувати обліковий запис у {APP_NAME}, перейдіть за посиланням "
            f"(діє {human_duration(minutes)}):\n{link}\n\n"
            "Якщо ви не реєструвалися, просто проігноруйте цей лист."
        ),
    )


def password_reset_mail(to: str, name: str, link: str, minutes: int) -> Mail:
    return Mail(
        to=to,
        subject="Відновлення пароля",
        body=(
            f"Вітаємо, {name}!\n\n"
            f"Ми отримали запит на відновлення пароля в {APP_NAME}. Щоб задати новий пароль, "
            f"перейдіть за посиланням (діє {human_duration(minutes)}, можна скористатися лише раз):\n{link}\n\n"
            "Якщо ви не надсилали цей запит, проігноруйте лист — пароль залишиться без змін."
        ),
    )
