from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://gitinsight:gitinsight@localhost:5432/gitinsight"

    # Безпека
    secret_key: str = "change-me-in-production"
    encryption_key: str = ""  # Fernet-ключ; якщо порожній — виводиться із secret_key (лише для dev)
    jwt_expire_minutes: int = 60 * 8
    first_admin_email: str = ""  # користувач із цим e-mail отримає роль ADMIN при реєстрації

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
