from app.domain.entities import Role, User
from app.domain.exceptions import AuthenticationError, ConflictError
from app.domain.ports import PasswordHasher, TokenIssuer, UnitOfWork, UserStore


class RegisterUser:
    def __init__(self, users: UserStore, hasher: PasswordHasher, uow: UnitOfWork, first_admin_email: str = ""):
        self.users, self.hasher, self.uow = users, hasher, uow
        self.first_admin_email = first_admin_email.strip().lower()

    def execute(self, email: str, name: str, password: str) -> User:
        email = email.strip().lower()
        if self.users.get_by_email(email):
            raise ConflictError("Користувач із таким e-mail вже існує")
        role = Role.ADMIN if self.first_admin_email and email == self.first_admin_email else Role.MEMBER
        user = self.users.add(
            User(email=email, name=name.strip(), password_hash=self.hasher.hash(password), role=role)
        )
        self.uow.commit()
        return user


class LoginUser:
    def __init__(self, users: UserStore, hasher: PasswordHasher, tokens: TokenIssuer):
        self.users, self.hasher, self.tokens = users, hasher, tokens

    def execute(self, email: str, password: str) -> tuple[User, str]:
        user = self.users.get_by_email(email.strip().lower())
        if user is None or not self.hasher.verify(password, user.password_hash):
            raise AuthenticationError("Невірний e-mail або пароль")
        if not user.is_active:
            raise AuthenticationError("Обліковий запис вимкнено")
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
