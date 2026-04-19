"""Asset-class inference and trade-direction normalization utilities."""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Symbol pattern tables
# ---------------------------------------------------------------------------

# Major & minor forex pairs are exactly 6 uppercase alpha characters where
# both halves are known ISO-4217 currency codes.  We keep a generous set so
# that crosses like NZDCHF still match.
_FOREX_CURRENCIES: set[str] = {
    "AUD",
    "CAD",
    "CHF",
    "CNH",
    "CZK",
    "DKK",
    "EUR",
    "GBP",
    "HKD",
    "HUF",
    "ILS",
    "JPY",
    "MXN",
    "NOK",
    "NZD",
    "PLN",
    "RON",
    "RUB",
    "SEK",
    "SGD",
    "TRY",
    "USD",
    "ZAR",
}

_INDEX_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^(US30|US500|US2000|USTEC|NAS100|NASDAQ|SPX500|SPX|NDX)", re.IGNORECASE),
    re.compile(r"^(DAX|DE30|DE40|GER40|GER30)", re.IGNORECASE),
    re.compile(r"^(UK100|FTSE|EU50|STOXX|FRA40|CAC)", re.IGNORECASE),
    re.compile(r"^(JP225|JPN225|NIKKEI|AUS200|HK50|HSI|CHINA50|CN50)", re.IGNORECASE),
    re.compile(r"^(VIX|VOLATILITY|DXY|USDX|DOLLAR)", re.IGNORECASE),
]

_COMMODITY_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^(XAUUSD|XAGUSD|XAUEUR|XAGEUR|GOLD|SILVER)", re.IGNORECASE),
    re.compile(r"^(XPTUSD|XPDUSD|PLATINUM|PALLADIUM)", re.IGNORECASE),
    re.compile(r"^(USOIL|UKOIL|BRENT|WTI|CRUDE|NGAS|NATGAS)", re.IGNORECASE),
    re.compile(r"^(COCOA|COFFEE|SUGAR|COTTON|WHEAT|CORN|SOYBEAN)", re.IGNORECASE),
    re.compile(r"^(COPPER|HG|LUMBER)", re.IGNORECASE),
]

# Crypto patterns match symbols that are crypto trading pairs, not arbitrary
# substrings.  Each pattern requires the crypto ticker to appear either at
# the start or after a non-letter character, and to be followed by a known
# quote currency (USD, USDT, USDC, BTC, EUR, GBP, ...) or end-of-string.
_CRYPTO_QUOTE_SUFFIX = r"(?:USDT?C?|BTC|EUR|GBP|BUSD|PERP|SWAP)?$"

_CRYPTO_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^BTC" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^ETH" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^XRP" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^LTC" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^SOL" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^DOGE" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^ADA" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^DOT" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^BNB" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
    re.compile(r"^AVAX" + _CRYPTO_QUOTE_SUFFIX, re.IGNORECASE),
]

# Direction synonyms --------------------------------------------------------
_LONG_SYNONYMS: set[str] = {"buy", "long", "b", "1", "+1"}
_SHORT_SYNONYMS: set[str] = {"sell", "short", "s", "-1", "0"}


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


def infer_asset_class(symbol: str) -> str:
    """Return the probable asset class for a trading symbol.

    Categories (in priority order):
        * ``"forex"``     — 6-char pairs composed of two known currency codes
        * ``"index"``     — well-known equity-index CFD names
        * ``"commodity"`` — metals, energies, softs
        * ``"crypto"``    — symbols containing BTC, ETH, etc.
        * ``"stock"``     — fallback for everything else

    Args:
        symbol: The raw instrument symbol as it appears in the statement.

    Returns:
        One of ``"forex"``, ``"index"``, ``"commodity"``, ``"crypto"``,
        or ``"stock"``.
    """
    sym = symbol.strip().upper().replace(".", "").replace("/", "").replace("_", "")

    # --- Forex: two 3-letter currency codes back to back ---------------
    if len(sym) == 6 and sym[:3] in _FOREX_CURRENCIES and sym[3:] in _FOREX_CURRENCIES:
        return "forex"

    # Some brokers append a suffix (e.g., EURUSD.i, EURUSDm) — strip last
    # 1-2 non-alpha chars / micro suffix and re-check.
    stripped = re.sub(r"[^A-Z]+$", "", sym)
    if stripped != sym and len(stripped) == 6:
        if stripped[:3] in _FOREX_CURRENCIES and stripped[3:] in _FOREX_CURRENCIES:
            return "forex"

    # --- Index ---------------------------------------------------------
    for pat in _INDEX_PATTERNS:
        if pat.search(sym):
            return "index"

    # --- Commodity -----------------------------------------------------
    for pat in _COMMODITY_PATTERNS:
        if pat.search(sym):
            return "commodity"

    # --- Crypto (checked broadly — symbol *contains* a crypto name) ----
    for pat in _CRYPTO_PATTERNS:
        if pat.search(sym):
            return "crypto"

    # --- Fallback: stock -----------------------------------------------
    return "stock"


def normalize_direction(raw: str) -> str:
    """Normalize a raw direction/type string to ``"long"`` or ``"short"``.

    Recognized long synonyms:  buy, long, b, 1, +1
    Recognized short synonyms: sell, short, s, -1, 0

    Args:
        raw: The raw direction string from the statement.

    Returns:
        ``"long"`` or ``"short"``.

    Raises:
        ValueError: If *raw* cannot be mapped to either direction.
    """
    cleaned = str(raw).strip().lower()
    if cleaned in _LONG_SYNONYMS:
        return "long"
    if cleaned in _SHORT_SYNONYMS:
        return "short"
    raise ValueError(f"Cannot normalize direction: {raw!r}")
