"""Manual-only Yahoo! Shopping official API keyword search.

This tool has no connection to price history, monitoring, Supabase, or LINE.
"""
from __future__ import annotations

import logging
import os

from fetchers.base import PriceFetchError
from fetchers.yahoo import YahooShoppingPriceFetcher


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run_keyword_search(fetcher: YahooShoppingPriceFetcher, keyword: str) -> int:
    """Search one keyword and log at most five safe, selected result fields."""
    try:
        results = fetcher.search(keyword, limit=5)
    except PriceFetchError as exc:
        logger.error("Yahoo商品キーワード検索失敗: error_type=%s", type(exc).__name__)
        return 1
    if not results:
        logger.info("Yahoo商品キーワード検索結果: count=0")
        return 0
    logger.info("Yahoo商品キーワード検索結果: count=%d", len(results))
    for index, item in enumerate(results, start=1):
        logger.info(
            "候補%d: name=%s item_code=%s price_yen=%d url=%s",
            index,
            item.name,
            item.code,
            item.price,
            item.url,
        )
    return 0


def main() -> int:
    if os.getenv("YAHOO_SHOPPING_KEYWORD_SEARCH") != "1":
        logger.error("Yahoo商品キーワード検索は手動専用です。YAHOO_SHOPPING_KEYWORD_SEARCH=1 を設定してください")
        return 2
    keyword = os.getenv("YAHOO_SHOPPING_SEARCH_KEYWORD")
    if not keyword:
        logger.error("Yahoo商品キーワード検索には YAHOO_SHOPPING_SEARCH_KEYWORD が必要です")
        return 2
    return run_keyword_search(YahooShoppingPriceFetcher(os.getenv("YAHOO_SHOPPING_CLIENT_ID")), keyword)


if __name__ == "__main__":
    raise SystemExit(main())
