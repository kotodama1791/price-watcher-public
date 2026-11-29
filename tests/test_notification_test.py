import json
from dataclasses import replace
from pathlib import Path

import watch
from config import Settings


class RecordingNotifier:
    sent: list[tuple[dict, object]] = []

    def __init__(self, *args, **kwargs):
        pass

    def send_anomaly(self, product, anomaly):
        self.sent.append((product, anomaly))


def test_notification_test_mode_is_isolated_and_sends_on_each_unique_test_id(tmp_path, monkeypatch):
    products_file = tmp_path / "products.json"
    products_file.write_text(json.dumps({"default_drop_percent": 30, "products": [{
        "id": "normal-product", "name": "Normal", "url": "https://example.invalid/normal"
    }]}), encoding="utf-8")
    base_settings = Settings(
        database_path=tmp_path / "history.sqlite3",
        products_file=products_file,
        database_url=None,
        amazon_creators_api_credential_id=None,
        amazon_creators_api_credential_secret=None,
        amazon_partner_tag=None,
        line_channel_access_token="test-token",
        line_user_id="test-user",
        test_seed_price_yen=10_000,
        test_notification_product_id="line-notification-test-run-1",
    )
    monkeypatch.setenv("DUMMY_PRICE_YEN", "6500")
    monkeypatch.setattr(watch, "LineNotifier", RecordingNotifier)
    monkeypatch.setattr(watch, "load_settings", lambda: base_settings)

    RecordingNotifier.sent.clear()
    watch.run()
    second_settings = replace(base_settings, test_notification_product_id="line-notification-test-run-2")
    monkeypatch.setattr(watch, "load_settings", lambda: second_settings)
    watch.run()

    assert [product["id"] for product, _ in RecordingNotifier.sent] == [
        "line-notification-test-run-1",
        "line-notification-test-run-2",
    ]
    assert all(product["id"] != "normal-product" for product, _ in RecordingNotifier.sent)


def test_workflow_assigns_a_unique_notification_test_product_id():
    workflow = (Path(__file__).parents[1] / ".github" / "workflows" / "watch.yml").read_text(encoding="utf-8")

    assert "PRICE_BOT_NOTIFICATION_TEST_PRODUCT_ID" in workflow
    assert "github.run_id" in workflow
    assert "github.run_attempt" in workflow
