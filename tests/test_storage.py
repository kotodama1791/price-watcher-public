from storage import PriceStorage


def test_stores_history_and_alert_state(tmp_path):
    storage = PriceStorage(tmp_path / "history.sqlite3")
    storage.initialize()
    storage.add_price("product-1", 10_000)
    storage.add_price("product-1", 9_500)

    assert storage.recent_prices("product-1") == [9_500, 10_000]
    assert storage.get_alert_state("product-1") == (False, None)

    storage.set_alert_state("product-1", True, 10_000)
    assert storage.get_alert_state("product-1") == (True, 10_000)

    storage.set_alert_state("product-1", False, None)
    assert storage.get_alert_state("product-1") == (False, None)
