from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://repository_analyzer:repository_analyzer@localhost:5432/repository_analyzer"

    # Безпека
    secret_key: str = "change-me-in-production"
    encryption_key: str = ""  # Fernet-ключ; якщо порожній — виводиться із secret_key (лише для dev)
    jwt_expire_minutes: int = 60 * 8
    first_admin_email: str = ""  # користувач із цим e-mail отримає роль ADMIN при реєстрації

    # Пошта (SMTP). Якщо SMTP_HOST порожній — листи не надсилаються, а виводяться в лог.
    smtp_host: str = ""
    smtp_port: int = 587  # 587 -> STARTTLS, 465 -> SSL
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""  # адреса відправника; якщо порожньо — береться SMTP_USER
    frontend_url: str = "http://localhost:5173"  # база для посилань у листах

    # Токени з листів (одноразові, з обмеженим терміном дії)
    activation_token_minutes: int = 60 * 24
    password_reset_token_minutes: int = 30
    email_cooldown_seconds: int = 60  # мінімальний інтервал між листами одного типу для одного користувача

    # Захист від brute force
    login_max_attempts: int = 5  # невдалих спроб входу...
    login_lockout_minutes: int = 15  # ...після яких вхід блокується на цей час

    # CAPTCHA (Google reCAPTCHA v2). Порожній секрет вимикає перевірку.
    recaptcha_site_key: str = ""
    recaptcha_secret_key: str = ""
    recaptcha_verify_url: str = "https://www.google.com/recaptcha/api/siteverify"

    # GitHub
    github_api_url: str = "https://api.github.com"
    github_token: str = ""  # серверний токен для публічних репозиторіїв (вищий rate limit)
    github_max_rate_limit_wait: int = 900  # секунд; довше чекати не будемо — завдання FAILED

    # Аналіз
    inactivity_days: int = 7

    # Web
    cors_origins: str = "http://localhost:5173,http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
