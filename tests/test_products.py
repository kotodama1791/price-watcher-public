import json

import pytest

from products import ProductAlreadyRegisteredError, load_products, preview_yahoo_product, register_yahoo_product


def write_catalog(path, products=None):
    path.write_text(json.dumps({"default_drop_percent": 30, "products": products or []}), encoding="utf-8")


def test_yahoo_registration_is_disabled_and_preserves_no_price_history_data(tmp_path):
    catalog = tmp_path / "products.json"
    write_catalog(catalog)

    preview = preview_yahoo_product(
        catalog, item_code="store_item-1", name="対象商品", url="https://example.invalid/item", price_yen=6500
    )
    registered = register_yahoo_product(catalog, preview)

    assert registered["source"] == "yahoo"
    assert registered["item_code"] == "store_item-1"
    assert registered["enabled"] is False
    assert "validated_price_yen" not in registered
    assert load_products(catalog)[0]["enabled"] is False


def test_duplicate_yahoo_source_and_item_code_does_not_change_catalog(tmp_path):
    catalog = tmp_path / "products.json"
    write_catalog(catalog, [{
        "id": "yahoo-existing", "name": "Existing", "url": "https://example.invalid/existing",
        "source": "yahoo", "item_code": "store_item-1", "enabled": False,
    }])
    before = catalog.read_text(encoding="utf-8")

    with pytest.raises(ProductAlreadyRegisteredError):
        preview_yahoo_product(
            catalog, item_code="store_item-1", name="対象商品", url="https://example.invalid/item", price_yen=6500
        )

    assert catalog.read_text(encoding="utf-8") == before


def test_existing_products_default_to_enabled_for_backward_compatibility(tmp_path):
    catalog = tmp_path / "products.json"
    write_catalog(catalog, [{"id": "old", "name": "Old", "url": "https://example.invalid/old"}])

    assert load_products(catalog)[0]["enabled"] is True
