"""Мінімальні міграції без Alembic: лише додавання колонок, яких бракує в уже створених таблицях."""
import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

log = logging.getLogger(__name__)


def apply_light_migrations(engine: Engine) -> None:
    """`create_all` створює нові таблиці, але не змінює існуючі."""
    insp = inspect(engine)
    if not insp.has_table("users"):
        return
    columns = {c["name"] for c in insp.get_columns("users")}
    if "email_verified" not in columns:
        log.info("Міграція: додаємо users.email_verified (існуючі користувачі вважаються підтвердженими)")
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT TRUE"))
