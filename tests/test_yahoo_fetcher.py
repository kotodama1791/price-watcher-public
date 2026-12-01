import pytest
import requests

from fetchers.registry import FetcherRegistry
from fetchers.yahoo import (
    YAHOO_SHOPPING_ITEM_SEARCH_URL,
    YahooApiAuthenticationError,
    YahooApiConfigurationError,
    YahooApiRateLimitError,
    YahooApiRequestError,
    YahooItemNotFoundError,
    YahooPriceUnavailableError,
    YahooShoppingPriceFetcher,
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, json_error=None):
        self.status_code = status_code
        self._payload = payload
        self._json_error = json_error

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("response details must not be exposed")

    def json(self):
        if self._json_error:
            raise self._json_error
        return self._payload


def test_fetches_only_exact_matching_product_code(monkeypatch):
    observed = {}

    def fake_get(url, *, params, timeout):
        observed.update(url=url, params=params, timeout=timeout)
        return FakeResponse(payload={"hits": [
            {"code": "wrong-code", "name": "Wrong", "price": 1, "url": "https://example.invalid/wrong"},
            {"code": "store_item-1", "name": "対象商品", "price": 6500, "url": "https://example.invalid/item"},
        ]})

    monkeypatch.setattr("fetchers.yahoo.requests.get", fake_get)
    price = YahooShoppingPriceFetcher("client-id", timeout_seconds=7).fetch(
        {"id": "yahoo-1", "item_code": "store_item-1"}
    )

    assert price == 6500
    assert observed == {
        "url": YAHOO_SHOPPING_ITEM_SEARCH_URL,
        "params": {"appid": "client-id", "query": "store_item-1", "results": 50},
        "timeout": 7,
    }


def test_fetch_item_returns_name_and_price_for_exact_match(monkeypatch):
    monkeypatch.setattr(
        "fetchers.yahoo.requests.get",
        lambda *args, **kwargs: FakeResponse(payload={"hits": [{
            "code": "store_item-1", "name": "対象商品", "price": 6500, "url": "https://example.invalid/item"
        }]}),
    )

    item = YahooShoppingPriceFetcher("client-id").fetch_item({"item_code": "store_item-1"})

    assert (item.code, item.name, item.price, item.url) == (
        "store_item-1", "対象商品", 6500, "https://example.invalid/item"
    )


def test_search_returns_at_most_five_safe_fields(monkeypatch):
    observed = {}

    def fake_get(url, *, params, timeout):
        observed.update(url=url, params=params, timeout=timeout)
        return FakeResponse(payload={"hits": [
            {"code": "store_item-1", "name": "対象商品", "price": 6500, "url": "https://example.invalid/item"},
            {"code": "invalid", "name": "", "price": 1, "url": "https://example.invalid/invalid"},
        ]})

    monkeypatch.setattr("fetchers.yahoo.requests.get", fake_get)
    results = YahooShoppingPriceFetcher("client-id", timeout_seconds=7).search("イヤホン")

    assert [(item.code, item.name, item.price, item.url) for item in results] == [
        ("store_item-1", "対象商品", 6500, "https://example.invalid/item")
    ]
    assert observed == {
        "url": YAHOO_SHOPPING_ITEM_SEARCH_URL,
        "params": {"appid": "client-id", "query": "イヤホン", "results": 5},
        "timeout": 7,
    }


def test_search_rejects_empty_keyword_and_out_of_range_limit():
    fetcher = YahooShoppingPriceFetcher("client-id")
    with pytest.raises(YahooApiConfigurationError):
        fetcher.search("  ")
    with pytest.raises(YahooApiConfigurationError):
        fetcher.search("イヤホン", limit=6)


def test_configuration_error_occurs_without_network_access():
    with pytest.raises(YahooApiConfigurationError, match="YAHOO_SHOPPING_CLIENT_ID"):
        YahooShoppingPriceFetcher(None).fetch({"id": "yahoo-1"})


def test_registry_selects_yahoo_source():
    registry = FetcherRegistry([YahooShoppingPriceFetcher(None)])
    with pytest.raises(YahooApiConfigurationError):
        registry.fetch({"id": "yahoo-1", "source": "yahoo", "item_code": "store_item-1"})


@pytest.mark.parametrize(
    "status_code,error_type",
    [(401, YahooApiAuthenticationError), (403, YahooApiAuthenticationError), (429, YahooApiRateLimitError), (500, YahooApiRequestError)],
)
def test_handles_safe_http_failures(monkeypatch, status_code, error_type):
    monkeypatch.setattr("fetchers.yahoo.requests.get", lambda *args, **kwargs: FakeResponse(status_code=status_code))
    with pytest.raises(error_type):
        YahooShoppingPriceFetcher("client-id").fetch({"id": "yahoo-1", "item_code": "store_item-1"})


@pytest.mark.parametrize(
    "payload,error_type",
    [
        ({"hits": []}, YahooItemNotFoundError),
        ({"hits": [{"code": "different", "name": "Other", "price": 6500, "url": "https://example.invalid/other"}]}, YahooItemNotFoundError),
        ({"hits": [{"code": "store_item-1", "name": "商品"}]}, YahooPriceUnavailableError),
        ({"hits": "invalid"}, YahooApiRequestError),
    ],
)
def test_handles_not_found_and_invalid_prices(monkeypatch, payload, error_type):
    monkeypatch.setattr("fetchers.yahoo.requests.get", lambda *args, **kwargs: FakeResponse(payload=payload))
    with pytest.raises(error_type):
        YahooShoppingPriceFetcher("client-id").fetch({"id": "yahoo-1", "item_code": "store_item-1"})


def test_handles_invalid_json_without_response_body(monkeypatch):
    monkeypatch.setattr(
        "fetchers.yahoo.requests.get",
        lambda *args, **kwargs: FakeResponse(json_error=ValueError("secret response body")),
    )
    with pytest.raises(YahooApiRequestError) as error:
        YahooShoppingPriceFetcher("client-id").fetch({"id": "yahoo-1", "item_code": "store_item-1"})
    assert "secret" not in str(error.value)


def test_waits_one_second_between_requests(monkeypatch):
    clock_values = iter([100.0, 100.2, 101.2])
    waits = []
    monkeypatch.setattr("fetchers.yahoo.requests.get", lambda *args, **kwargs: FakeResponse(payload={"hits": [{"code": "store_item-1", "name": "商品", "price": 6500, "url": "https://example.invalid/item"}]}))
    fetcher = YahooShoppingPriceFetcher("client-id", _clock=lambda: next(clock_values), _sleep=waits.append)

    fetcher.fetch({"id": "yahoo-1", "item_code": "store_item-1"})
    fetcher.fetch({"id": "yahoo-1", "item_code": "store_item-1"})

    assert waits == pytest.approx([0.8])
