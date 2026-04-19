import pytest

from fund_intel.parsers.normalizer import infer_asset_class, normalize_direction


@pytest.mark.parametrize(
    "symbol,expected",
    [
        # Forex
        ("EURUSD", "forex"),
        ("GBPJPY", "forex"),
        ("USDCHF", "forex"),
        # Crypto
        ("BTCUSD", "crypto"),
        ("ETHUSD", "crypto"),
        # Indices
        ("US30", "index"),
        ("NAS100", "index"),
        ("SPX500", "index"),
        # Commodities
        ("XAUUSD", "commodity"),
        ("XAGUSD", "commodity"),
        ("WTI", "commodity"),
        # Fallback for anything that doesn't match the other classifiers
        ("RANDOMXYZ", "stock"),
    ],
)
def test_infer_asset_class(symbol: str, expected: str) -> None:
    assert infer_asset_class(symbol) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("buy", "long"),
        ("Buy", "long"),
        ("long", "long"),
        ("sell", "short"),
        ("Sell", "short"),
        ("short", "short"),
    ],
)
def test_normalize_direction(raw: str, expected: str) -> None:
    assert normalize_direction(raw) == expected
