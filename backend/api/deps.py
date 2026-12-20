"""Shared dependencies: one database handle and one secret box per process."""

from __future__ import annotations

from functools import lru_cache

from ..config import SETTINGS
from ..database import Database
from ..security import SecretBox


@lru_cache(maxsize=1)
def db() -> Database:
    database = Database(SETTINGS.database_path)
    database.init()
    return database


@lru_cache(maxsize=1)
def secret_box() -> SecretBox:
    return SecretBox(SETTINGS.secrets_dir, SETTINGS.secret_key)
