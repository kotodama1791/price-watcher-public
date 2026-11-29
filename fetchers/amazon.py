"""Amazon official API integration boundary.

No webpage requests, scraping, CAPTCHA handling, or access-limit bypasses are implemented here.
"""
from __future__ import annotations

from dataclasses import dataclass

from .base import PriceFetchError


class AmazonApiConfigurationError(PriceFetchError):
    """Amazon official API prerequisites are not configured."""


class AmazonApiUnavailableError(PriceFetchError):
    """The official API client is intentionally not enabled yet."""


@dataclass(frozen=True)
class AmazonCreatorsApiFetcher:
    """Preparation for Amazon's official Creators API only.

    Credential validation is implemented now. Actual HTTP calls are deliberately deferred
    until the account is eligible and the official API contract is configured and tested.
    """

    credential_id: str | None
    credential_secret: str | None
    partner_tag: str | None
    source_name: str = "amazon"

    def fetch(self, product: dict) -> int:
        missing = self._missing_configuration(product)
        if missing:
            raise AmazonApiConfigurationError(
                "Amazon Creators API is not ready; configure: " + ", ".join(missing)
            )
        raise AmazonApiUnavailableError(
            "Amazon Creators API request execution is not enabled yet; no Amazon webpage was accessed"
        )

    def _missing_configuration(self, product: dict) -> list[str]:
        missing: list[str] = []
        if not self.credential_id:
            missing.append("AMAZON_CREATORS_API_CREDENTIAL_ID")
        if not self.credential_secret:
            missing.append("AMAZON_CREATORS_API_CREDENTIAL_SECRET")
        if not self.partner_tag:
            missing.append("AMAZON_PARTNER_TAG")
        if not product.get("asin"):
            missing.append("product.asin")
        return missing


# Kept as an explicit Amazon-oriented name for future callers.
AmazonPriceFetcher = AmazonCreatorsApiFetcher
