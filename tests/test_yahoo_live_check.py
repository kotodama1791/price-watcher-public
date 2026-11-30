import logging
from pathlib import Path

from fetchers.yahoo import YahooApiRequestError, YahooShoppingItem
from yahoo_live_check import run_live_check


class SuccessfulFetcher:
    def fetch_item(self, product):
        assert product == {"item_code": "store_item-1"}
        return YahooShoppingItem("store_item-1", "対象商品", 6500)


class FailingFetcher:
    def fetch_item(self, product):
        raise YahooApiRequestError("response body must not appear in logs")


def test_live_check_logs_product_name_and_price(caplog):
    with caplog.at_level(logging.INFO):
        result = run_live_check(SuccessfulFetcher(), "store_item-1")

    assert result == 0
    assert "name=対象商品" in caplog.text
    assert "price_yen=6500" in caplog.text


def test_live_check_logs_only_error_type(caplog):
    with caplog.at_level(logging.ERROR):
        result = run_live_check(FailingFetcher(), "store_item-1")

    assert result == 1
    assert "error_type=YahooApiRequestError" in caplog.text
    assert "response body" not in caplog.text


def test_live_check_workflow_is_manual_only():
    workflow = (Path(__file__).parents[1] / ".github" / "workflows" / "yahoo-live-check.yml").read_text(
        encoding="utf-8"
    )

    assert "workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert "YAHOO_SHOPPING_LIVE_CHECK: \"1\"" in workflow
