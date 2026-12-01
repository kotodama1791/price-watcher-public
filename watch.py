"""Run the safe, dummy-data price monitoring workflow."""
from __future__ import annotations

import logging
import sqlite3
from statistics import median

from config import load_settings
from demo_seed import seed_missing_price_history
from detector import detect_large_drop, has_recovered
from notification_test import build_notification_test_product
from notifier import LineNotifier
from price_fetcher import PriceFetchError, create_fetcher_registry
from products import ProductCatalogError, load_products
from storage import StorageError, create_storage


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def log_storage_error(message: str, error: StorageError, product_id: str | None = None) -> None:
    """Log only allowlisted diagnostic fields; never render the underlying database exception."""
    fields = (
        f"operation={error.operation} error_type={error.error_type} "
        f"sqlstate={error.sqlstate or 'none'} category={error.category}"
    )
    if product_id is not None:
        fields = f"product_id={product_id} {fields}"
    logger.error("%s: %s", message, fields)


def active_products(products: list[dict]) -> list[dict]:
    """Keep existing products active by default; skip only explicitly disabled ones."""
    return [product for product in products if product["enabled"]]


def run() -> None:
    settings = load_settings()
    logger.info("監視開始")
    try:
        products = load_products(settings.products_file)
    except ProductCatalogError as exc:
        logger.error("監視設定読込失敗: error=%s", type(exc).__name__)
        return
    if settings.test_notification_product_id is not None:
        default_threshold = next(iter(products), {}).get("threshold_percent", 30)
        products = [build_notification_test_product(settings.test_notification_product_id, default_threshold)]
        logger.info("LINE通知テストモード: 通常商品は監視しません")
    else:
        products = active_products(products)
    logger.info("監視商品数: %d", len(products))
    storage = create_storage(settings.database_url, settings.database_path)
    try:
        storage.initialize()
    except StorageError as exc:
        log_storage_error("データベース初期化失敗", exc)
        return
    if settings.test_seed_price_yen is not None:
        seeded_count = seed_missing_price_history(storage, products, settings.test_seed_price_yen)
        logger.info("テスト用履歴を準備: seeded_products=%d", seeded_count)
    fetchers = create_fetcher_registry(settings)
    notifier = (LineNotifier(settings.line_channel_access_token, settings.line_user_id, settings.request_timeout_seconds)
                if settings.line_is_configured else None)
    if notifier is None:
        logger.warning("LINE通知設定なし: 通知は送信しません")

    for product in products:
        try:
            current_price = fetchers.fetch(product)
            previous_prices = storage.recent_prices(product["id"])
            storage.add_price(product["id"], current_price)
            logger.info("価格取得成功: product_id=%s price_yen=%d", product["id"], current_price)
        except StorageError as exc:
            log_storage_error("価格取得失敗", exc, product["id"])
            continue
        except (PriceFetchError, OSError, sqlite3.Error) as exc:
            logger.error("価格取得失敗: product_id=%s error=%s", product["id"], type(exc).__name__)
            continue

        if not previous_prices:
            logger.info("比較用履歴不足: product_id=%s", product["id"])
            continue
        reference_price = int(median(previous_prices))
        threshold = float(product["threshold_percent"])
        active, active_reference = storage.get_alert_state(product["id"])
        if active:
            if active_reference is not None and has_recovered(current_price, active_reference, threshold):
                storage.set_alert_state(product["id"], False, None)
                logger.info("価格正常化: product_id=%s", product["id"])
            continue

        anomaly = detect_large_drop(current_price, reference_price, threshold)
        if anomaly is None:
            continue
        logger.warning("異常検知: product_id=%s drop_percent=%.1f", product["id"], anomaly.drop_percent)
        if notifier is None:
            continue
        try:
            notifier.send_anomaly(product, anomaly)
        except Exception:
            # Do not mark sent: a later successful run can retry.
            continue
        storage.set_alert_state(product["id"], True, reference_price)
    logger.info("実行終了")


if __name__ == "__main__":
    run()
