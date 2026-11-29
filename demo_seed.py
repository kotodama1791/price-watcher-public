"""Explicit test-only helpers for testing notification delivery with dummy prices."""
from __future__ import annotations

from storage import PriceStorage


def seed_missing_price_history(storage: PriceStorage, products: list[dict], price_yen: int) -> int:
    """Seed one historical price per new product and return the number of rows added.

    This function is called only when PRICE_BOT_TEST_SEED_PRICE_YEN is explicitly set.
    It never overwrites or changes existing price history.
    """
    seeded_count = 0
    for product in products:
        if not storage.recent_prices(product["id"], limit=1):
            storage.add_price(product["id"], price_yen)
            seeded_count += 1
    return seeded_count
