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
