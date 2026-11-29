"""Isolated test-only data for verifying the LINE notification path."""
from __future__ import annotations


def build_notification_test_product(product_id: str, threshold_percent: float) -> dict:
    """Return a synthetic dummy product that never overlaps normal monitored products."""
    return {
        "id": product_id,
        "name": "LINE通知テスト用ダミー商品",
        "url": "https://example.invalid/price-watcher/notification-test",
        "source": "dummy",
        "threshold_percent": threshold_percent,
    }
