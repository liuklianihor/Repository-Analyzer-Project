from datetime import datetime


class DomainError(Exception):
    code = "domain_error"

    def __init__(self, message: str = ""):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    code = "not_found"


class AccessDeniedError(DomainError):
    code = "forbidden"


class AuthenticationError(DomainError):
    code = "unauthorized"


class ValidationError(DomainError):
    code = "validation_error"


class ConflictError(DomainError):
    code = "conflict"


class GitHubError(DomainError):
    code = "github_error"


class GitHubNotFoundError(GitHubError):
    code = "github_not_found"


class GitHubAuthError(GitHubError):
    code = "github_unauthorized"


class RateLimitExceededError(GitHubError):
    code = "rate_limit"

    def __init__(self, reset_at: datetime, message: str = ""):
        super().__init__(message or "Перевищено ліміт запитів GitHub API. Повторіть спробу пізніше.")
        self.reset_at = reset_at


class EmailNotVerifiedError(DomainError):
    code = "email_not_verified"

    def __init__(self, message: str = "Підтвердіть e-mail: перейдіть за посиланням з листа."):
        super().__init__(message)


class TooManyAttemptsError(DomainError):
    code = "too_many_attempts"

    def __init__(self, retry_after_seconds: int):
        minutes = max(1, -(-retry_after_seconds // 60))
        super().__init__(f"Забагато невдалих спроб входу. Спробуйте знову приблизно через {minutes} хв.")
        self.retry_after_seconds = retry_after_seconds


class InvalidTokenError(DomainError):
    code = "invalid_token"

    def __init__(self, message: str = "Посилання недійсне, уже використане або термін його дії минув."):
        super().__init__(message)


class CaptchaFailedError(DomainError):
    code = "captcha_failed"

    def __init__(self, message: str = "Не вдалося підтвердити, що ви не робот. Пройдіть перевірку ще раз."):
        super().__init__(message)
