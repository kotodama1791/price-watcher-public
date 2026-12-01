"""Manual, two-step registration of a verified Yahoo! Shopping product."""
from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

from fetchers.base import PriceFetchError
from fetchers.yahoo import YahooShoppingPriceFetcher
from products import ProductCatalogError, preview_yahoo_product, register_yahoo_product


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
DEFAULT_PRODUCTS_FILE = Path(__file__).resolve().parent / "products.json"


def run_registration(fetcher: YahooShoppingPriceFetcher, catalog_path: Path, item_code: str, *, confirm: bool) -> int:
    """Validate via API; only a separate explicit confirmation writes the catalog."""
    try:
        item = fetcher.fetch_item({"item_code": item_code})
        preview = preview_yahoo_product(
            catalog_path, item_code=item.code, name=item.name, url=item.url, price_yen=item.price
        )
    except (PriceFetchError, ProductCatalogError) as exc:
        logger.error("Yahoo商品登録準備失敗: error_type=%s", type(exc).__name__)
        return 1
    logger.info(
        "Yahoo商品登録確認: id=%s name=%s item_code=%s price_yen=%d enabled=%s",
        preview["id"], preview["name"], preview["item_code"], preview["validated_price_yen"], preview["enabled"],
    )
    if not confirm:
        logger.info("登録は未確定です。内容を確認後、--confirm を付けて再実行してください")
        return 0
    try:
        register_yahoo_product(catalog_path, preview)
    except ProductCatalogError as exc:
        logger.error("Yahoo商品登録失敗: error_type=%s", type(exc).__name__)
        return 1
    logger.info("Yahoo商品登録完了: item_code=%s enabled=false", preview["item_code"])
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Register one Yahoo Shopping item after API validation")
    parser.add_argument("--confirm", action="store_true", help="write the verified product to products.json")
    parser.add_argument("--products-file", type=Path, default=DEFAULT_PRODUCTS_FILE)
    arguments = parser.parse_args()
    if os.getenv("YAHOO_SHOPPING_REGISTER") != "1":
        logger.error("Yahoo商品登録は手動専用です。YAHOO_SHOPPING_REGISTER=1 を設定してください")
        return 2
    item_code = os.getenv("YAHOO_SHOPPING_REGISTER_ITEM_CODE")
    if not item_code:
        logger.error("Yahoo商品登録には YAHOO_SHOPPING_REGISTER_ITEM_CODE が必要です")
        return 2
    return run_registration(
        YahooShoppingPriceFetcher(os.getenv("YAHOO_SHOPPING_CLIENT_ID")),
        arguments.products_file,
        item_code,
        confirm=arguments.confirm,
    )


if __name__ == "__main__":
    raise SystemExit(main())
