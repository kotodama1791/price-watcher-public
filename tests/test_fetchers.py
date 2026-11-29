import pytest

from fetchers.amazon import AmazonApiConfigurationError, AmazonApiUnavailableError, AmazonCreatorsApiFetcher
from fetchers.dummy import DummyPriceFetcher
from fetchers.registry import FetcherRegistry
from price_fetcher import PriceFetchError


def test_registry_defaults_existing_products_to_dummy(monkeypatch):
    monkeypatch.setenv("DUMMY_PRICE_YEN", "10000")
    registry = FetcherRegistry([DummyPriceFetcher()])

    assert registry.fetch({"id": "existing-product"}) == 10_000


def test_registry_rejects_unknown_site_without_accessing_it():
    registry = FetcherRegistry([DummyPriceFetcher()])

    with pytest.raises(PriceFetchError, match="unsupported product source: future-site"):
        registry.fetch({"id": "future-product", "source": "future-site"})


def test_amazon_fetcher_explains_missing_requirements_without_network_access():
    fetcher = AmazonCreatorsApiFetcher(None, None, None)

    with pytest.raises(AmazonApiConfigurationError) as exc_info:
        fetcher.fetch({"id": "amazon-product", "source": "amazon"})

    message = str(exc_info.value)
    assert "AMAZON_CREATORS_API_CREDENTIAL_ID" in message
    assert "AMAZON_CREATORS_API_CREDENTIAL_SECRET" in message
    assert "AMAZON_PARTNER_TAG" in message
    assert "product.asin" in message


def test_amazon_fetcher_never_falls_back_to_scraping_when_configured():
    fetcher = AmazonCreatorsApiFetcher("credential-id", "credential-secret", "partner-tag")

    with pytest.raises(AmazonApiUnavailableError, match="no Amazon webpage was accessed"):
        fetcher.fetch({"id": "amazon-product", "source": "amazon", "asin": "B000000000"})
