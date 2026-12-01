"""Yahoo! Shopping Item Search API v3 integration (official API only)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import requests

from .base import PriceFetchError


YAHOO_SHOPPING_ITEM_SEARCH_URL = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"


class YahooApiConfigurationError(PriceFetchError):
    """The official API client ID or monitored product code is missing."""


class YahooApiAuthenticationError(PriceFetchError):
    """The official API rejected the Client ID without exposing response details."""


class YahooApiRateLimitError(PriceFetchError):
    """The official API temporarily limited requests."""


class YahooApiRequestError(PriceFetchError):
    """The official API request or JSON decoding failed safely."""


class YahooItemNotFoundError(PriceFetchError):
    """No returned result exactly matched the configured product code."""


class YahooPriceUnavailableError(PriceFetchError):
    """The matching product did not include a positive integer price."""


@dataclass(frozen=True)
class YahooShoppingItem:
    """Safe fields returned by the official API for an exact product-code match."""

    code: str
    name: str
    price: int
    url: str = ""


@dataclass(frozen=True)
class YahooShoppingSearchResult:
    """Safe display fields for one Yahoo! Shopping official API search result."""

    code: str
    name: str
    price: int
    url: str


@dataclass
class YahooShoppingPriceFetcher:
    """Fetch one item's price from Yahoo! Shopping's official v3 search API.

    No HTML retrieval or scraping is performed. Consecutive API calls from this
    process are spaced by at least one second to respect the documented limit.
    """

    client_id: str | None
    timeout_seconds: int = 10
    min_interval_seconds: float = 1.0
    source_name: str = "yahoo"
    _clock: Callable[[], float] = field(default=time.monotonic, repr=False)
    _sleep: Callable[[float], None] = field(default=time.sleep, repr=False)
    _last_request_started: float | None = field(default=None, init=False, repr=False)

    def fetch(self, product: dict) -> int:
        return self.fetch_item(product).price

    def fetch_item(self, product: dict) -> YahooShoppingItem:
        """Return the exact matching product's code, name, and current price."""
        item_code = product.get("item_code")
        if not self.client_id or not item_code:
            missing = []
            if not self.client_id:
                missing.append("YAHOO_SHOPPING_CLIENT_ID")
            if not item_code:
                missing.append("product.item_code")
            raise YahooApiConfigurationError("Yahoo Shopping API is not ready; configure: " + ", ".join(missing))
        payload = self._request_json({"appid": self.client_id, "query": item_code, "results": 50})
        return self._extract_item(payload, item_code)

    def search(self, keyword: str, limit: int = 5) -> list[YahooShoppingSearchResult]:
        """Search up to five official API results without touching monitor state."""
        if not self.client_id:
            raise YahooApiConfigurationError("Yahoo Shopping API is not ready; configure: YAHOO_SHOPPING_CLIENT_ID")
        if not keyword or not keyword.strip():
            raise YahooApiConfigurationError("Yahoo Shopping keyword search requires: keyword")
        if not 1 <= limit <= 5:
            raise YahooApiConfigurationError("Yahoo Shopping keyword search limit must be between 1 and 5")
        payload = self._request_json({"appid": self.client_id, "query": keyword.strip(), "results": limit})
        return self._extract_search_results(payload, limit)

    def _request_json(self, params: dict[str, object]) -> object:
        self._wait_for_rate_limit()
        try:
            response = requests.get(
                YAHOO_SHOPPING_ITEM_SEARCH_URL,
                params=params,
                timeout=self.timeout_seconds,
            )
            self._last_request_started = self._clock()
        except requests.RequestException as exc:
            raise YahooApiRequestError("Yahoo Shopping official API request failed") from exc
        self._raise_safe_http_error(response)
        try:
            return response.json()
        except ValueError as exc:
            raise YahooApiRequestError("Yahoo Shopping official API returned invalid JSON") from exc

    def _wait_for_rate_limit(self) -> None:
        if self._last_request_started is None:
            return
        remaining = self.min_interval_seconds - (self._clock() - self._last_request_started)
        if remaining > 0:
            self._sleep(remaining)

    @staticmethod
    def _raise_safe_http_error(response: requests.Response) -> None:
        status_code = response.status_code
        if status_code in {401, 403}:
            raise YahooApiAuthenticationError("Yahoo Shopping official API authentication failed")
        if status_code == 429:
            raise YahooApiRateLimitError("Yahoo Shopping official API rate limit reached")
        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            raise YahooApiRequestError("Yahoo Shopping official API request failed") from exc

    @staticmethod
    def _extract_item(payload: object, item_code: str) -> YahooShoppingItem:
        if not isinstance(payload, dict):
            raise YahooApiRequestError("Yahoo Shopping official API returned an unexpected response format")
        hits = payload.get("hits")
        if not isinstance(hits, list):
            raise YahooApiRequestError("Yahoo Shopping official API returned an unexpected response format")
        for item in hits:
            if not isinstance(item, dict) or item.get("code") != item_code:
                continue
            price = item.get("price")
            if isinstance(price, int) and price > 0:
                name = item.get("name")
                if not isinstance(name, str) or not name.strip():
                    raise YahooApiRequestError("Yahoo Shopping official API returned an item without a name")
                url = item.get("url")
                if not isinstance(url, str) or not url:
                    raise YahooApiRequestError("Yahoo Shopping official API returned an item without a URL")
                return YahooShoppingItem(code=item_code, name=name, price=price, url=url)
            raise YahooPriceUnavailableError(f"Yahoo Shopping price unavailable for item_code: {item_code}")
        raise YahooItemNotFoundError(f"Yahoo Shopping item not found for item_code: {item_code}")

    @staticmethod
    def _extract_search_results(payload: object, limit: int) -> list[YahooShoppingSearchResult]:
        if not isinstance(payload, dict) or not isinstance(payload.get("hits"), list):
            raise YahooApiRequestError("Yahoo Shopping official API returned an unexpected response format")
        results: list[YahooShoppingSearchResult] = []
        for item in payload["hits"]:
            if not isinstance(item, dict):
                continue
            code, name, price, url = item.get("code"), item.get("name"), item.get("price"), item.get("url")
            if not (isinstance(code, str) and code and isinstance(name, str) and name.strip()):
                continue
            if not (isinstance(price, int) and price > 0 and isinstance(url, str) and url):
                continue
            results.append(YahooShoppingSearchResult(code=code, name=name, price=price, url=url))
            if len(results) == limit:
                break
        return results
