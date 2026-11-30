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
    database_url: str | None
    amazon_creators_api_credential_id: str | None
    amazon_creators_api_credential_secret: str | None
    amazon_partner_tag: str | None
    line_channel_access_token: str | None
    line_user_id: str | None
    test_seed_price_yen: int | None
    test_notification_product_id: str | None
    request_timeout_seconds: int = 10
    rakuten_application_id: str | None = None
    rakuten_access_key: str | None = None
    yahoo_shopping_client_id: str | None = None

    @property
    def line_is_configured(self) -> bool:
        return bool(self.line_channel_access_token and self.line_user_id)


def load_settings() -> Settings:
    test_seed_price_yen = _read_optional_positive_int("PRICE_BOT_TEST_SEED_PRICE_YEN")
    test_notification_product_id = os.getenv("PRICE_BOT_NOTIFICATION_TEST_PRODUCT_ID") or None
    if test_seed_price_yen is not None and test_notification_product_id is None:
        raise ValueError(
            "PRICE_BOT_TEST_SEED_PRICE_YEN requires PRICE_BOT_NOTIFICATION_TEST_PRODUCT_ID"
        )
    return Settings(
        database_path=Path(os.getenv("PRICE_BOT_DATABASE", str(DEFAULT_DATABASE_FILE))),
        products_file=Path(os.getenv("PRICE_BOT_PRODUCTS_FILE", str(DEFAULT_PRODUCTS_FILE))),
        database_url=os.getenv("DATABASE_URL"),
        amazon_creators_api_credential_id=os.getenv("AMAZON_CREATORS_API_CREDENTIAL_ID"),
        amazon_creators_api_credential_secret=os.getenv("AMAZON_CREATORS_API_CREDENTIAL_SECRET"),
        amazon_partner_tag=os.getenv("AMAZON_PARTNER_TAG"),
        line_channel_access_token=os.getenv("LINE_CHANNEL_ACCESS_TOKEN"),
        line_user_id=os.getenv("LINE_USER_ID"),
        test_seed_price_yen=test_seed_price_yen,
        test_notification_product_id=test_notification_product_id,
        rakuten_application_id=os.getenv("RAKUTEN_APPLICATION_ID"),
        rakuten_access_key=os.getenv("RAKUTEN_ACCESS_KEY"),
        yahoo_shopping_client_id=os.getenv("YAHOO_SHOPPING_CLIENT_ID"),
    )


def _read_optional_positive_int(name: str) -> int | None:
    value = os.getenv(name)
    if not value:
        return None
    try:
        number = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a positive integer") from exc
    if number <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return number
