"""LINE Messaging API client; never log access tokens or response bodies."""
from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from detector import Anomaly


logger = logging.getLogger(__name__)
LINE_PUSH_URL = "https://api.line.me/v2/bot/message/push"


class LineNotifier:
    def __init__(self, channel_access_token: str, user_id: str, timeout_seconds: int = 10):
        self._channel_access_token = channel_access_token
        self._user_id = user_id
        self._timeout_seconds = timeout_seconds

    def send_anomaly(self, product: dict, anomaly: Anomaly) -> None:
        detected_at = datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y-%m-%d %H:%M:%S JST")
        text = (
            "価格異常を検知しました\n"
            f"商品名: {product['name']}\n"
            f"現在価格: ¥{anomaly.current_price:,}\n"
            f"比較価格: ¥{anomaly.reference_price:,}\n"
            f"値下がり率: {anomaly.drop_percent:.1f}%\n"
            f"検知日時: {detected_at}\n"
            f"商品URL: {product['url']}"
        )
        try:
            response = requests.post(
                LINE_PUSH_URL,
                headers={"Authorization": f"Bearer {self._channel_access_token}"},
                json={"to": self._user_id, "messages": [{"type": "text", "text": text}]},
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            status = getattr(exc.response, "status_code", None)
            logger.error("LINE通知失敗: status=%s error=%s", status, type(exc).__name__)
            raise
        logger.info("LINE通知成功: product_id=%s", product["id"])
