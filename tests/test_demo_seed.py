from demo_seed import seed_missing_price_history
from storage import PriceStorage


def test_seeds_only_products_without_history(tmp_path):
    storage = PriceStorage(tmp_path / "history.sqlite3")
    storage.initialize()
    products = [
        {"id": "new-product"},
        {"id": "existing-product"},
    ]
    storage.add_price("existing-product", 9_000)

    seeded = seed_missing_price_history(storage, products, 10_000)

    assert seeded == 1
    assert storage.recent_prices("new-product") == [10_000]
    assert storage.recent_prices("existing-product") == [9_000]
