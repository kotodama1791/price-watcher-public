"""SQLite persistence for observations and alert state."""
from __future__ import annotations

import sqlite3
from pathlib import Path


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
