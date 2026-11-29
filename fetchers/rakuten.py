"""Rakuten Ichiba Item Search API integration (official API only)."""
from __future__ import annotations

from dataclasses import dataclass

import requests

from .base import PriceFetchError


RAKUTEN_ICHIBA_ITEM_SEARCH_URL = (
    "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260701"
)


class RakutenApiConfigurationError(PriceFetchError):
    """Required official API settings or product item code are missing."""


class RakutenApiRequestError(PriceFetchError):
    """The official API request failed; response content is intentionally hidden."""


class RakutenItemNotFoundError(PriceFetchError):
    """No item matching the requested item code was returned."""


class RakutenPriceUnavailableError(PriceFetchError):
    """The returned item did not contain a valid price."""


@dataclass(frozen=True)
class RakutenPriceFetcher:
    """Fetch a current yen price through Rakuten's official item search API."""

    application_id: str | None
    access_key: str | None
    timeout_seconds: int = 10
    source_name: str = "rakuten"

    def fetch(self, product: dict) -> int:
        missing = self._missing_configuration(product)
        if missing:
            raise RakutenApiConfigurationError(
                "Rakuten Ichiba Item Search API is not ready; configure: " + ", ".join(missing)
            )
        try:
            response = requests.get(
                RAKUTEN_ICHIBA_ITEM_SEARCH_URL,
                params={"applicationId": self.application_id, "itemCode": product["item_code"], "format": "json"},
                headers={"accessKey": self.access_key},
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise RakutenApiRequestError("Rakuten official API request failed") from exc
        return self._extract_price(payload, product["item_code"])

    def _missing_configuration(self, product: dict) -> list[str]:
        missing: list[str] = []
        if not self.application_id:
            missing.append("RAKUTEN_APPLICATION_ID")
        if not self.access_key:
            missing.append("RAKUTEN_ACCESS_KEY")
        if not product.get("item_code"):
            missing.append("product.item_code")
        return missing

    @staticmethod
    def _extract_price(payload: object, item_code: str) -> int:
        if not isinstance(payload, dict):
            raise RakutenApiRequestError("Rakuten official API returned an unexpected response format")
        items = payload.get("Items")
        if not isinstance(items, list) or not items:
            raise RakutenItemNotFoundError(f"Rakuten item not found for item_code: {item_code}")
        for entry in items:
            item = entry.get("Item", entry) if isinstance(entry, dict) else None
            if not isinstance(item, dict) or item.get("itemCode") != item_code:
                continue
            price = item.get("itemPrice")
            if isinstance(price, int) and price > 0:
                return price
            raise RakutenPriceUnavailableError(f"Rakuten item price unavailable for item_code: {item_code}")
        raise RakutenItemNotFoundError(f"Rakuten item not found for item_code: {item_code}")
