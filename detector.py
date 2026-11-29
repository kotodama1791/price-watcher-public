"""Price anomaly decision logic. All amounts are integer yen."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Anomaly:
    current_price: int
    reference_price: int
    drop_percent: float


def detect_large_drop(current_price: int, reference_price: int, threshold_percent: float) -> Anomaly | None:
    """Return an anomaly when current price is at least threshold % below reference."""
    if current_price <= 0 or reference_price <= 0 or threshold_percent <= 0:
        return None
    drop_percent = (reference_price - current_price) / reference_price * 100
    if drop_percent >= threshold_percent:
        return Anomaly(current_price, reference_price, drop_percent)
    return None


def has_recovered(current_price: int, reference_price: int, threshold_percent: float) -> bool:
    """An alert may be sent again only after price is no longer anomalously low."""
    return detect_large_drop(current_price, reference_price, threshold_percent) is None
