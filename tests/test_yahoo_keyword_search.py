import logging
from pathlib import Path

from fetchers.yahoo import YahooApiRequestError, YahooShoppingSearchResult
from yahoo_keyword_search import run_keyword_search


class SuccessfulFetcher:
    def search(self, keyword, limit):
        assert keyword == "ワイヤレスイヤホン"
        assert limit == 5
        return [
            YahooShoppingSearchResult("store_item-1", "対象商品", 6500, "https://example.invalid/item-1"),
            YahooShoppingSearchResult("store_item-2", "別の商品", 7200, "https://example.invalid/item-2"),
        ]


class FailingFetcher:
    def search(self, keyword, limit):
        raise YahooApiRequestError("response body must not be logged")


def test_keyword_search_logs_at_most_safe_result_fields(caplog):
    with caplog.at_level(logging.INFO):
        result = run_keyword_search(SuccessfulFetcher(), "ワイヤレスイヤホン")

    assert result == 0
    assert "count=2" in caplog.text
    assert "name=対象商品" in caplog.text
    assert "item_code=store_item-1" in caplog.text
    assert "price_yen=6500" in caplog.text
    assert "url=https://example.invalid/item-1" in caplog.text


def test_keyword_search_logs_only_safe_error_type(caplog):
    with caplog.at_level(logging.ERROR):
        result = run_keyword_search(FailingFetcher(), "test")

    assert result == 1
    assert "error_type=YahooApiRequestError" in caplog.text
    assert "response body" not in caplog.text


def test_keyword_search_workflow_is_manual_only():
    workflow = (Path(__file__).parents[1] / ".github" / "workflows" / "yahoo-keyword-search.yml").read_text(
        encoding="utf-8"
    )

    assert "workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert "YAHOO_SHOPPING_KEYWORD_SEARCH: \"1\"" in workflow
