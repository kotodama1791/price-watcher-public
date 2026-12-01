import json

import pytest

from watch import active_products, load_products


def test_load_products_uses_default_threshold(tmp_path):
    config_file = tmp_path / "products.json"
    config_file.write_text(json.dumps({"default_drop_percent": 25, "products": [{
        "id": "item-1", "name": "Item", "url": "https://example.invalid/item"
    }]}), encoding="utf-8")

    products = load_products(config_file)

    assert products[0]["threshold_percent"] == 25


def test_load_products_rejects_missing_required_field(tmp_path):
    config_file = tmp_path / "products.json"
    config_file.write_text(json.dumps({"products": [{"id": "item-1"}]}), encoding="utf-8")

    with pytest.raises(ValueError, match="name"):
        load_products(config_file)


def test_explicitly_disabled_products_are_not_monitored():
    products = [
        {"id": "enabled", "enabled": True},
        {"id": "disabled", "enabled": False},
    ]

    assert [product["id"] for product in active_products(products)] == ["enabled"]
