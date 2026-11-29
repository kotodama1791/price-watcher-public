"""Dummy source used for tests and safe development."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from .base import PriceFetchError


logger = logging.getLogger(__name__)


@dataclass
class DummyPriceFetcher:
    """A safe development source; no e-commerce website is accessed."""

    default_price: int = 10_000
    source_name: str = "dummy"

    def fetch(self, product: dict) -> int:
        raw_price = os.getenv("DUMMY_PRICE_YEN")
        try:
            price = int(raw_price) if raw_price else self.default_price
        except ValueError as exc:
            raise PriceFetchError("DUMMY_PRICE_YEN must be a positive integer") from exc
        if price <= 0:
            raise PriceFetchError("dummy price must be positive")
        logger.info("ダミー価格を取得: product_id=%s", product["id"])
        return price
