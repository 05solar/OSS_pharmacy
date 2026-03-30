import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "pharmacy.db"))


def ensure_database() -> None:
    os.makedirs(os.path.dirname(DEFAULT_DATABASE_PATH), exist_ok=True)
    with sqlite3.connect(DEFAULT_DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS pharmacy (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hpid TEXT NOT NULL UNIQUE,
                name TEXT,
                address TEXT,
                tel TEXT,
                lat REAL,
                lon REAL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS pharmacy_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cache_key TEXT NOT NULL UNIQUE,
                response_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


@contextmanager
def get_connection():
    ensure_database()
    connection = sqlite3.connect(DEFAULT_DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()
