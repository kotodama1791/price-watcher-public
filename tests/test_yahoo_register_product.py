import json
import logging

from fetchers.yahoo import YahooShoppingItem
from yahoo_register_product import run_registration


class SuccessfulFetcher:
    def fetch_item(self, product):
        assert product == {"item_code": "store_item-1"}
        return YahooShoppingItem("store_item-1", "対象商品", 6500, "https://example.invalid/item")


def test_preview_does_not_write_and_confirm_registers_disabled_product(tmp_path, caplog):
    catalog = tmp_path / "products.json"
    catalog.write_text(json.dumps({"default_drop_percent": 30, "products": []}), encoding="utf-8")
    before = catalog.read_text(encoding="utf-8")

    with caplog.at_level(logging.INFO):
        preview_result = run_registration(SuccessfulFetcher(), catalog, "store_item-1", confirm=False)

    assert preview_result == 0
    assert catalog.read_text(encoding="utf-8") == before
    assert "登録は未確定" in caplog.text

    assert run_registration(SuccessfulFetcher(), catalog, "store_item-1", confirm=True) == 0
    product = json.loads(catalog.read_text(encoding="utf-8"))["products"][0]
    assert product["enabled"] is False
    assert product["item_code"] == "store_item-1"
