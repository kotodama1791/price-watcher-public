"""Compatibility exports and construction for site-specific price fetchers."""
from __future__ import annotations

from config import Settings
from fetchers import AmazonCreatorsApiFetcher, DummyPriceFetcher, FetcherRegistry, PriceFetchError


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
        ]
    )


__all__ = ["DummyPriceFetcher", "PriceFetchError", "create_fetcher_registry"]
