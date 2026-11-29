"""Routing for site-specific fetchers; add future sites without changing watch.py."""
from __future__ import annotations

from .base import PriceFetchError, PriceFetcher


class FetcherRegistry:
    def __init__(self, fetchers: list[PriceFetcher]):
        self._fetchers = {fetcher.source_name: fetcher for fetcher in fetchers}

    def fetch(self, product: dict) -> int:
        source_name = product.get("source", "dummy")
        fetcher = self._fetchers.get(source_name)
        if fetcher is None:
            raise PriceFetchError(f"unsupported product source: {source_name}")
        return fetcher.fetch(product)
