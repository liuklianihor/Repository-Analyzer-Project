from dataclasses import dataclass
from datetime import timedelta

from app.domain.entities import Mail, Role, TokenPurpose, User, utcnow
from app.domain.exceptions import (
    AuthenticationError, CaptchaFailedError, ConflictError, EmailNotVerifiedError, NotFoundError,
    TooManyAttemptsError, ValidationError,
)
from app.domain.ports import (
    CaptchaVerifier, EmailTokenStore, LoginAttemptStore, PasswordHasher, TokenIssuer, UnitOfWork, UserStore,
)

from .email_tokens import MailIssuer, load_valid_token

MIN_PASSWORD_LENGTH = 8


@dataclass(frozen=True)
class LoginPolicy:
    max_attempts: int = 5
    lockout_minutes: int = 15


class RegisterUser:
    """Реєстрація: перевірка CAPTCHA -> створення неактивованого акаунта -> лист з посиланням активації."""

    def __init__(
        self, users: UserStore, hasher: PasswordHasher, captcha: CaptchaVerifier, issuer: MailIssuer,
        uow: UnitOfWork, first_admin_email: str = "",
    ):
        self.users, self.hasher, self.captcha, self.issuer, self.uow = users, hasher, captcha, issuer, uow
        self.first_admin_email = first_admin_email.strip().lower()

    def execute(
        self, email: str, name: str, password: str, captcha_token: str | None = None, remote_ip: str | None = None,
    ) -> tuple[User, Mail | None]:
        if self.captcha.enabled and not self.captcha.verify(captcha_token, remote_ip):
            raise CaptchaFailedError()
        email = email.strip().lower()
        if self.users.get_by_email(email):
            raise ConflictError("Користувач із таким e-mail вже існує")
        role = Role.ADMIN if self.first_admin_email and email == self.first_admin_email else Role.MEMBER
        user = self.users.add(
            User(email=email, name=name.strip(), password_hash=self.hasher.hash(password), role=role,
                 email_verified=False)
        )
        mail = self.issuer.issue(user, TokenPurpose.ACTIVATION, respect_cooldown=False)
        self.uow.commit()
        return user, mail


class ActivateAccount:
    def __init__(self, users: UserStore, tokens: EmailTokenStore, uow: UnitOfWork):
        self.users, self.tokens, self.uow = users, tokens, uow

    def execute(self, raw_token: str) -> None:
        token = load_valid_token(self.tokens, raw_token, TokenPurpose.ACTIVATION)
        self.users.update(token.user_id, email_verified=True)
        self.tokens.mark_used(token.id, utcnow())
        self.uow.commit()


class ResendActivation:
    """Повторна відправка листа. Відповідь для клієнта завжди однакова — не розкриваємо, чи існує e-mail."""

    def __init__(self, users: UserStore, issuer: MailIssuer, uow: UnitOfWork):
        self.users, self.issuer, self.uow = users, issuer, uow

    def execute(self, email: str) -> Mail | None:
        user = self.users.get_by_email(email.strip().lower())
        if user is None or user.email_verified or not user.is_active:
            return None
        mail = self.issuer.issue(user, TokenPurpose.ACTIVATION)
        self.uow.commit()
        return mail


class RequestPasswordReset:
    def __init__(self, users: UserStore, issuer: MailIssuer, uow: UnitOfWork):
        self.users, self.issuer, self.uow = users, issuer, uow

    def execute(self, email: str) -> Mail | None:
        user = self.users.get_by_email(email.strip().lower())
        if user is None or not user.is_active:
            return None
        mail = self.issuer.issue(user, TokenPurpose.PASSWORD_RESET)
        self.uow.commit()
        return mail


class ResetPassword:
    def __init__(
        self, users: UserStore, tokens: EmailTokenStore, attempts: LoginAttemptStore, hasher: PasswordHasher,
        uow: UnitOfWork,
    ):
        self.users, self.tokens, self.attempts, self.hasher, self.uow = users, tokens, attempts, hasher, uow

    def execute(self, raw_token: str, new_password: str) -> None:
        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(f"Пароль має містити щонайменше {MIN_PASSWORD_LENGTH} символів")
        token = load_valid_token(self.tokens, raw_token, TokenPurpose.PASSWORD_RESET)
        user = self.users.get(token.user_id)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        # Перехід за посиланням з пошти підтверджує і володіння адресою — тож e-mail вважаємо підтвердженим.
        self.users.update(user.id, password_hash=self.hasher.hash(new_password), email_verified=True)
        self.tokens.mark_used(token.id, utcnow())
        self.tokens.delete_unused(user.id, TokenPurpose.PASSWORD_RESET)
        self.attempts.clear(user.email)  # після відновлення пароля блокування входу знімається
        self.uow.commit()


class LoginUser:
    """Вхід із захистом від brute force: не більше `max_attempts` невдалих спроб за `lockout_minutes`."""

    def __init__(
        self, users: UserStore, hasher: PasswordHasher, tokens: TokenIssuer, attempts: LoginAttemptStore,
        uow: UnitOfWork, policy: LoginPolicy = LoginPolicy(),
    ):
        self.users, self.hasher, self.tokens, self.attempts, self.uow = users, hasher, tokens, attempts, uow
        self.policy = policy

    def _retry_after(self, email: str) -> int | None:
        """Скільки секунд лишилося до розблокування, або None, якщо вхід не заблоковано."""
        now = utcnow()
        window = timedelta(minutes=self.policy.lockout_minutes)
        fails = self.attempts.failures_since(email, now - window)
        if len(fails) < self.policy.max_attempts:
            return None
        # блокування триває, доки найстаріша з останніх `max_attempts` невдач не вийде з вікна
        unlock_at = fails[len(fails) - self.policy.max_attempts] + window
        return max(1, int((unlock_at - now).total_seconds()) + 1)

    def execute(self, email: str, password: str) -> tuple[User, str]:
        email = email.strip().lower()
        # Блокування перевіряємо ДО пароля: інакше підбір триває, навіть коли ліміт вичерпано.
        retry = self._retry_after(email)
        if retry is not None:
            raise TooManyAttemptsError(retry)

        user = self.users.get_by_email(email)
        if user is None:
            self.hasher.verify_dummy(password)  # вирівнюємо час відповіді, щоб не розкривати наявність e-mail
            ok = False
        else:
            ok = self.hasher.verify(password, user.password_hash)

        if not ok:
            self.attempts.record_failure(email, utcnow())
            self.uow.commit()  # без коміту невдача не збережеться (далі викидається виняток)
            retry = self._retry_after(email)
            if retry is not None:
                raise TooManyAttemptsError(retry)
            raise AuthenticationError("Невірний e-mail або пароль")

        assert user is not None
        self.attempts.clear(email)
        self.uow.commit()
        if not user.is_active:
            raise AuthenticationError("Обліковий запис вимкнено")
        if not user.email_verified:
            raise EmailNotVerifiedError()
        return user, self.tokens.issue(user.id, user.role.value)


class AuthenticateUser:
    """JWT -> актуальний користувач із БД (роль і статус перевіряються щоразу)."""

    def __init__(self, users: UserStore, tokens: TokenIssuer):
        self.users, self.tokens = users, tokens

    def execute(self, token: str) -> User:
        user = self.users.get(self.tokens.decode(token))
        if user is None or not user.is_active:
            raise AuthenticationError("Користувача не знайдено або обліковий запис вимкнено")
        return user
