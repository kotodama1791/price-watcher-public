"""Compatibility exports and construction for site-specific price fetchers."""
from __future__ import annotations

from config import Settings
from fetchers import (
    AmazonCreatorsApiFetcher,
    DummyPriceFetcher,
    FetcherRegistry,
    PriceFetchError,
    RakutenPriceFetcher,
    YahooShoppingPriceFetcher,
)


def create_fetcher_registry(settings: Settings) -> FetcherRegistry:
    """Construct all supported sources without logging credentials."""
    return FetcherRegistry(
        [
            DummyPriceFetcher(),
            AmazonCreatorsApiFetcher(
                credential_id=settings.amazon_creators_api_credential_id,
                credential_secret=settings.amazon_creators_api_credential_secret,
                partner_tag=settings.amazon_partner_tag,
            ),
            RakutenPriceFetcher(
                application_id=settings.rakuten_application_id,
                access_key=settings.rakuten_access_key,
                timeout_seconds=settings.request_timeout_seconds,
            ),
            YahooShoppingPriceFetcher(
                client_id=settings.yahoo_shopping_client_id,
                timeout_seconds=settings.request_timeout_seconds,
            ),
        ]
    )


__all__ = ["DummyPriceFetcher", "PriceFetchError", "create_fetcher_registry"]
