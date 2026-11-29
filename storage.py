"""Persistence backends for price observations and notification state."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Protocol

import psycopg


class Storage(Protocol):
    def initialize(self) -> None: ...
    def recent_prices(self, product_id: str, limit: int = 20) -> list[int]: ...
    def add_price(self, product_id: str, price_yen: int) -> None: ...
    def get_alert_state(self, product_id: str) -> tuple[bool, int | None]: ...
    def set_alert_state(self, product_id: str, active: bool, reference_price_yen: int | None) -> None: ...


class StorageError(RuntimeError):
    """A database operation failed with diagnostics safe for application logs."""

    def __init__(self, operation: str, cause: psycopg.Error):
        self.operation = operation
        self.error_type = type(cause).__name__
        self.sqlstate = _safe_sqlstate(cause)
        self.category = _error_category(cause, self.sqlstate)
        super().__init__(f"PostgreSQL {operation} failed")


def _safe_sqlstate(cause: psycopg.Error) -> str | None:
    sqlstate = getattr(cause, "sqlstate", None)
    return sqlstate if isinstance(sqlstate, str) and len(sqlstate) == 5 and sqlstate.isalnum() else None


def _error_category(cause: psycopg.Error, sqlstate: str | None) -> str:
    """Classify without examining exception text, which can contain connection details."""
    if sqlstate == "42P01":
        return "missing_table"
    if sqlstate in {"28000", "28P01"}:
        return "authentication_failed"
    if sqlstate == "42501":
        return "insufficient_privilege"
    if sqlstate == "3D000":
        return "database_unavailable"
    if sqlstate == "53300":
        return "too_many_connections"
    if sqlstate == "57014":
        return "query_cancelled_or_timeout"
    if sqlstate is not None and sqlstate.startswith("08"):
        return "connection_failed"
    if isinstance(cause, psycopg.OperationalError):
        return "connection_failed"
    return "database_error"


class PriceStorage:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS price_history (
                  id INTEGER PRIMARY KEY,
                  product_id TEXT NOT NULL,
                  price_yen INTEGER NOT NULL CHECK(price_yen > 0),
                  observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_price_history_product
                  ON price_history(product_id, id);
                CREATE TABLE IF NOT EXISTS alert_state (
                  product_id TEXT PRIMARY KEY,
                  active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0, 1)),
                  reference_price_yen INTEGER,
                  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def recent_prices(self, product_id: str, limit: int = 20) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT price_yen FROM price_history WHERE product_id = ? ORDER BY id DESC LIMIT ?",
                (product_id, limit),
            ).fetchall()
        return [row[0] for row in rows]

    def add_price(self, product_id: str, price_yen: int) -> None:
        with self._connect() as conn:
            conn.execute("INSERT INTO price_history(product_id, price_yen) VALUES (?, ?)", (product_id, price_yen))

    def get_alert_state(self, product_id: str) -> tuple[bool, int | None]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT active, reference_price_yen FROM alert_state WHERE product_id = ?", (product_id,)
            ).fetchone()
        return (bool(row[0]), row[1]) if row else (False, None)

    def set_alert_state(self, product_id: str, active: bool, reference_price_yen: int | None) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO alert_state(product_id, active, reference_price_yen, updated_at)
                   VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(product_id) DO UPDATE SET active=excluded.active,
                     reference_price_yen=excluded.reference_price_yen, updated_at=CURRENT_TIMESTAMP""",
                (product_id, int(active), reference_price_yen),
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database_path)


class PostgresPriceStorage:
    """Supabase PostgreSQL backend; the connection URL is never logged or stored in tables."""

    def __init__(self, database_url: str):
        self._database_url = database_url

    def initialize(self) -> None:
        try:
            with self._connect() as conn, conn.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS price_history (
                      id BIGSERIAL PRIMARY KEY,
                      product_id TEXT NOT NULL,
                      price_yen INTEGER NOT NULL CHECK(price_yen > 0),
                      observed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute(
                    """CREATE INDEX IF NOT EXISTS idx_price_history_product
                       ON price_history(product_id, id DESC)"""
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS alert_state (
                      product_id TEXT PRIMARY KEY,
                      active BOOLEAN NOT NULL DEFAULT FALSE,
                      reference_price_yen INTEGER,
                      updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute("ALTER TABLE price_history ENABLE ROW LEVEL SECURITY")
                cursor.execute("ALTER TABLE alert_state ENABLE ROW LEVEL SECURITY")
        except psycopg.Error as exc:
            raise StorageError("initialization", exc) from exc

    def recent_prices(self, product_id: str, limit: int = 20) -> list[int]:
        try:
            with self._connect() as conn, conn.cursor() as cursor:
                cursor.execute(
                    "SELECT price_yen FROM price_history WHERE product_id = %s ORDER BY id DESC LIMIT %s",
                    (product_id, limit),
                )
                return [row[0] for row in cursor.fetchall()]
        except psycopg.Error as exc:
            raise StorageError("read", exc) from exc

    def add_price(self, product_id: str, price_yen: int) -> None:
        try:
            with self._connect() as conn, conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO price_history(product_id, price_yen) VALUES (%s, %s)",
                    (product_id, price_yen),
                )
        except psycopg.Error as exc:
            raise StorageError("write", exc) from exc

    def get_alert_state(self, product_id: str) -> tuple[bool, int | None]:
        try:
            with self._connect() as conn, conn.cursor() as cursor:
                cursor.execute(
                    "SELECT active, reference_price_yen FROM alert_state WHERE product_id = %s", (product_id,)
                )
                row = cursor.fetchone()
        except psycopg.Error as exc:
            raise StorageError("read", exc) from exc
        return (bool(row[0]), row[1]) if row else (False, None)

    def set_alert_state(self, product_id: str, active: bool, reference_price_yen: int | None) -> None:
        try:
            with self._connect() as conn, conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO alert_state(product_id, active, reference_price_yen, updated_at)
                       VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                       ON CONFLICT(product_id) DO UPDATE SET active=EXCLUDED.active,
                         reference_price_yen=EXCLUDED.reference_price_yen, updated_at=CURRENT_TIMESTAMP""",
                    (product_id, active, reference_price_yen),
                )
        except psycopg.Error as exc:
            raise StorageError("write", exc) from exc

    def _connect(self):
        # SSL is mandatory. Disabling prepared statements also supports Supabase transaction pooler.
        return psycopg.connect(self._database_url, sslmode="require", prepare_threshold=None)


def create_storage(database_url: str | None, database_path: Path) -> Storage:
    """Use PostgreSQL only when an explicit DATABASE_URL is supplied."""
    return PostgresPriceStorage(database_url) if database_url else PriceStorage(database_path)
