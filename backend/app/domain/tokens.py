"""Генерація одноразових токенів. У листі — «сирий» токен, у БД — лише його хеш."""
import hashlib
import secrets


def new_token() -> tuple[str, str]:
    """-> (токен для листа, хеш для БД)."""
    raw = secrets.token_urlsafe(32)  # 256 біт ентропії
    return raw, hash_token(raw)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
