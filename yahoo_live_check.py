"""Manual-only Yahoo! Shopping official API price check.

This script does not read or write price history, notify LINE, or run the watcher.
"""
from __future__ import annotations

import logging
import os

from fetchers.base import PriceFetchError
from fetchers.yahoo import YahooShoppingPriceFetcher


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run_live_check(fetcher: YahooShoppingPriceFetcher, item_code: str) -> int:
    """Fetch and log only safe product fields from one explicitly specified item."""
    try:
        item = fetcher.fetch_item({"item_code": item_code})
    except PriceFetchError as exc:
        logger.error("Yahoo商品取得テスト失敗: error_type=%s", type(exc).__name__)
        return 1
    logger.info("Yahoo商品取得テスト成功: item_code=%s name=%s price_yen=%d", item.code, item.name, item.price)
    return 0


def main() -> int:
    if os.getenv("YAHOO_SHOPPING_LIVE_CHECK") != "1":
        logger.error("Yahoo商品取得テストは手動専用です。YAHOO_SHOPPING_LIVE_CHECK=1 を設定してください")
        return 2
    item_code = os.getenv("YAHOO_SHOPPING_TEST_ITEM_CODE")
    if not item_code:
        logger.error("Yahoo商品取得テストには YAHOO_SHOPPING_TEST_ITEM_CODE が必要です")
        return 2
    fetcher = YahooShoppingPriceFetcher(os.getenv("YAHOO_SHOPPING_CLIENT_ID"))
    return run_live_check(fetcher, item_code)


if __name__ == "__main__":
    raise SystemExit(main())
