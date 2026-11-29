"""Shared contracts for compliant product-price sources."""
from __future__ import annotations

from typing import Protocol


class PriceFetchError(RuntimeError):
    """A safe, user-facing failure while obtaining a price."""


class PriceFetcher(Protocol):
    """A source-specific fetcher that returns an integer yen price."""

    source_name: str

    def fetch(self, product: dict) -> int: ...
