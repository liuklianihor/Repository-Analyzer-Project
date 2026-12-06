import base64
import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.domain.exceptions import AuthenticationError


class FernetTokenCipher:
    """Симетричне шифрування токенів GitHub у БД."""

    def __init__(self, key: str = "", fallback_secret: str = ""):
        if not key:  # dev-режим: ключ виводиться із SECRET_KEY
            key = base64.urlsafe_b64encode(hashlib.sha256(fallback_secret.encode()).digest()).decode()
        self._fernet = Fernet(key.encode())

    def encrypt(self, plain: str) -> str:
        return self._fernet.encrypt(plain.encode()).decode()

    def decrypt(self, encrypted: str) -> str:
        try:
            return self._fernet.decrypt(encrypted.encode()).decode()
        except InvalidToken as e:
            raise AuthenticationError("Не вдалося розшифрувати токен (змінився ключ шифрування?)") from e


class BcryptPasswordHasher:
    """Паролі зберігаються лише як bcrypt-хеші."""

    def hash(self, password: str) -> str:
        return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode()[:72], password_hash.encode())
        except ValueError:
            return False

    def verify_dummy(self, password: str) -> None:
        """Той самий обсяг роботи, що й справжня перевірка (захист від визначення існування e-mail за часом)."""
        try:
            bcrypt.checkpw(password.encode()[:72], _dummy_hash())
        except ValueError:
            pass


_DUMMY_HASH: bytes | None = None


def _dummy_hash() -> bytes:
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt())
    return _DUMMY_HASH


class JwtService:
    def __init__(self, secret: str, expire_minutes: int = 480, algorithm: str = "HS256"):
        self.secret, self.expire, self.algorithm = secret, expire_minutes, algorithm

    def issue(self, user_id: int, role: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {"sub": str(user_id), "role": role, "iat": now, "exp": now + timedelta(minutes=self.expire)}
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def decode(self, token: str) -> int:
        try:
            payload = jwt.decode(token, self.secret, algorithms=[self.algorithm])
            return int(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as e:
            raise AuthenticationError("Недійсний або прострочений токен доступу") from e
