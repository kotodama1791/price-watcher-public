"""公開可能な設定と、環境変数から取得する秘密情報をまとめる。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PRODUCTS_FILE = BASE_DIR / "products.json"
DEFAULT_DATABASE_FILE = BASE_DIR / "data" / "price_history.sqlite3"


@dataclass(frozen=True)
class Settings:
    """Secrets are intentionally read only from environment variables."""

    database_path: Path
    products_file: Path
    line_channel_access_token: str | None
    line_user_id: str | None
    request_timeout_seconds: int = 10

    @property
    def line_is_configured(self) -> bool:
        return bool(self.line_channel_access_token and self.line_user_id)


def load_settings() -> Settings:
    return Settings(
        database_path=Path(os.getenv("PRICE_BOT_DATABASE", str(DEFAULT_DATABASE_FILE))),
        products_file=Path(os.getenv("PRICE_BOT_PRODUCTS_FILE", str(DEFAULT_PRODUCTS_FILE))),
        line_channel_access_token=os.getenv("LINE_CHANNEL_ACCESS_TOKEN"),
        line_user_id=os.getenv("LINE_USER_ID"),
    )
