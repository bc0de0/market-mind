"""The Stock class: constructor checks, access rules, getters and methods."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from backend.models.stock import ListingPeriod, Stock


def make_stock(listing: ListingPeriod | None = None) -> Stock:
    """Build a valid stock."""
    return Stock(
        uuid4(), " alpha ", "Sample Alpha Ltd", "IN", listing or ListingPeriod(date(2020, 1, 1))
    )


def test_constructor_cleans_the_ticker() -> None:
    assert make_stock().ticker == "ALPHA"


@pytest.mark.parametrize(
    ("ticker", "name", "market"),
    [("", "Name", "IN"), ("ABC", " ", "IN"), ("ABC", "Name", "UK")],
    ids=["empty-ticker", "blank-name", "unknown-market"],
)
def test_constructor_refuses_bad_values(ticker: str, name: str, market: str) -> None:
    with pytest.raises(ValueError, match=r"cannot be empty|market must be"):
        Stock(uuid4(), ticker, name, market, ListingPeriod(date(2020, 1, 1)))


def test_private_id_is_hidden_but_readable_through_its_getter() -> None:
    stock = make_stock()
    assert not hasattr(stock, "__stock_id")  # name mangling hides it
    assert stock.stock_id is not None


def test_getters_have_no_setters() -> None:
    stock = make_stock()
    with pytest.raises(AttributeError):
        stock.ticker = "OTHER"  # type: ignore[misc]


def test_a_later_delisted_stock_counts_before_its_delisting() -> None:
    stock = make_stock(ListingPeriod(date(2012, 1, 1), delisted_on=date(2024, 6, 28)))
    assert stock.is_listed_on(date(2020, 1, 1))
    assert not stock.is_listed_on(date(2024, 6, 28))
    assert not stock.is_listed_on(date(2011, 12, 31))


def test_delisting_before_listing_is_refused() -> None:
    with pytest.raises(ValueError, match="delisted_on"):
        ListingPeriod(date(2020, 1, 1), delisted_on=date(2019, 1, 1))


def test_position_value_is_exact() -> None:
    assert Stock.position_value(Decimal("0.10"), 3) == Decimal("0.30")


def test_position_value_refuses_negative_shares() -> None:
    with pytest.raises(ValueError, match="shares"):
        Stock.position_value(Decimal("100"), -1)


def test_simple_return() -> None:
    assert Stock.simple_return(Decimal("200"), Decimal("210")) == Decimal("0.05")


def test_stocks_with_the_same_id_are_equal() -> None:
    stock = make_stock()
    twin = Stock(stock.stock_id, "ALPHA", "Renamed Ltd", "IN", ListingPeriod(date(2020, 1, 1)))
    assert stock == twin
    assert len({stock, twin}) == 1
