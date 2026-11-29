import pytest
import requests

from fetchers.rakuten import (
    RAKUTEN_ICHIBA_ITEM_SEARCH_URL,
    RakutenApiConfigurationError,
    RakutenApiRequestError,
    RakutenItemNotFoundError,
    RakutenPriceFetcher,
    RakutenPriceUnavailableError,
)
from fetchers.registry import FetcherRegistry


class FakeResponse:
    def __init__(self, payload=None, error=None, json_error=None):
        self.payload = payload
        self.error = error
        self.json_error = json_error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        if self.json_error:
            raise self.json_error
        return self.payload


def configured_fetcher():
    return RakutenPriceFetcher("app-id", "access-key", timeout_seconds=7)


def test_fetches_price_by_item_code_from_official_api(monkeypatch):
    observed = {}

    def fake_get(url, *, params, headers, timeout):
        observed.update(url=url, params=params, headers=headers, timeout=timeout)
        return FakeResponse({"Items": [{"Item": {"itemCode": "shop:sku-1", "itemPrice": 6500}}]})

    monkeypatch.setattr("fetchers.rakuten.requests.get", fake_get)

    price = configured_fetcher().fetch({"id": "rakuten-1", "item_code": "shop:sku-1"})

    assert price == 6500
    assert observed == {
        "url": RAKUTEN_ICHIBA_ITEM_SEARCH_URL,
        "params": {"applicationId": "app-id", "itemCode": "shop:sku-1", "format": "json"},
        "headers": {"accessKey": "access-key"},
        "timeout": 7,
    }


def test_rejects_missing_credentials_or_item_code_without_request():
    with pytest.raises(RakutenApiConfigurationError, match="RAKUTEN_APPLICATION_ID"):
        RakutenPriceFetcher(None, None).fetch({"id": "rakuten-1"})


def test_registry_selects_rakuten_source():
    registry = FetcherRegistry([RakutenPriceFetcher(None, None)])

    with pytest.raises(RakutenApiConfigurationError):
        registry.fetch({"id": "rakuten-1", "source": "rakuten", "item_code": "shop:sku-1"})


@pytest.mark.parametrize(
    "payload,exception_type",
    [
        ({"Items": []}, RakutenItemNotFoundError),
        ({"Items": [{"Item": {"itemCode": "shop:sku-1"}}]}, RakutenPriceUnavailableError),
        ({"Items": [{"Item": {"itemCode": "other:sku", "itemPrice": 6500}}]}, RakutenItemNotFoundError),
    ],
)
def test_handles_missing_items_and_prices(monkeypatch, payload, exception_type):
    monkeypatch.setattr("fetchers.rakuten.requests.get", lambda *args, **kwargs: FakeResponse(payload))

    with pytest.raises(exception_type):
        configured_fetcher().fetch({"id": "rakuten-1", "item_code": "shop:sku-1"})


def test_hides_http_error_response_details(monkeypatch):
    monkeypatch.setattr(
        "fetchers.rakuten.requests.get",
        lambda *args, **kwargs: FakeResponse(error=requests.HTTPError("API body with secrets")),
    )

    with pytest.raises(RakutenApiRequestError) as exc_info:
        configured_fetcher().fetch({"id": "rakuten-1", "item_code": "shop:sku-1"})

    assert str(exc_info.value) == "Rakuten official API request failed"
