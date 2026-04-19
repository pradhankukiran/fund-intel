"""Generic CSV parser with configurable column-mapping presets."""

from __future__ import annotations

import csv
import io
import logging
from typing import Any

import pandas as pd

from .base import ParseResult, StatementParser
from .normalizer import infer_asset_class, normalize_direction

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Column mapping presets
# ---------------------------------------------------------------------------

PRESETS: dict[str, dict[str, str]] = {
    "default": {
        "ticket": "Ticket",
        "symbol": "Symbol",
        "type": "Type",
        "volume": "Volume",
        "open_time": "Open Time",
        "close_time": "Close Time",
        "open_price": "Open Price",
        "close_price": "Close Price",
        "commission": "Commission",
        "swap": "Swap",
        "profit": "Profit",
        "balance": "Balance",
    },
    "mt4": {
        "ticket": "Ticket",
        "symbol": "Symbol",
        "type": "Type",
        "volume": "Volume",
        "open_time": "Open Date",
        "close_time": "Close Date",
        "open_price": "Open Price",
        "close_price": "Close Price",
        "commission": "Commission",
        "swap": "Swap",
        "profit": "Profit",
        "balance": "Balance",
    },
    "myfxbook": {
        "ticket": "Id",
        "symbol": "Symbol",
        "type": "Action",
        "volume": "Lots",
        "open_time": "Open Date",
        "close_time": "Close Date",
        "open_price": "Open Price",
        "close_price": "Close Price",
        "commission": "Commission",
        "swap": "Swap",
        "profit": "Profit",
        "balance": "Balance",
    },
}


class CsvParser(StatementParser):
    """Parse trade history from CSV (or TSV / semicolon-delimited) files.

    The parser auto-detects the delimiter and uses a named preset (or a
    custom column mapping dict) to locate the relevant columns.

    Args:
        preset:         Name of a built-in preset from ``PRESETS``, or a
                        custom ``{canonical_name: csv_column_header}`` dict.
    """

    def __init__(self, preset: str | dict[str, str] = "default") -> None:
        if isinstance(preset, str):
            if preset not in PRESETS:
                raise ValueError(
                    f"Unknown preset {preset!r}. Available: {list(PRESETS)}"
                )
            self._mapping: dict[str, str] = PRESETS[preset]
        else:
            self._mapping = preset

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(
        self,
        content: str | bytes,
        filename: str,
        *,
        dayfirst: bool = False,
    ) -> ParseResult:
        """Parse CSV content into a ``ParseResult``.

        Args:
            content:   Raw CSV content (str or bytes).
            filename:  Original filename (used for logging, not parsing).
            dayfirst:  If ``True``, interpret ambiguous dates as DD/MM/YYYY
                       (European convention) rather than MM/DD/YYYY.

        Returns:
            Populated ``ParseResult``.
        """
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="replace")

        delimiter = self._detect_delimiter(content)
        df = pd.read_csv(
            io.StringIO(content),
            sep=delimiter,
            engine="python",
            dtype=str,
        )

        # Strip whitespace from column headers.
        df.columns = df.columns.str.strip()

        # Build a reverse mapping: canonical_name -> actual column found.
        col_map = self._resolve_columns(df.columns.tolist())

        trades: list[dict[str, Any]] = []

        for row_idx, row in df.iterrows():
            trade = self._parse_row(row, col_map, int(row_idx), dayfirst=dayfirst)
            if trade is not None:
                trades.append(trade)

        # Build daily snapshots from cumulative profit if balance column
        # is absent (common in CSV exports).
        # Attempt to derive the initial balance: if the first trade has a
        # profit and a preceding balance can be inferred (balance - profit),
        # use that; otherwise fall back to 0.
        initial_balance = 0.0
        closed_trades = sorted(
            [t for t in trades if t.get("close_time")],
            key=lambda t: t["close_time"],
        )
        if closed_trades:
            first_profit = closed_trades[0].get("profit", 0.0) or 0.0
            # If the first trade's profit *is* the balance change from 0,
            # we have no way to know the starting balance without extra
            # data.  However, if a "balance" column was resolved in the
            # CSV we can use the first row's balance minus its profit.
            bal_col = col_map.get("balance")
            if bal_col is not None:
                first_row_idx = closed_trades[0].get("source_row", 0)
                try:
                    raw_bal = str(df.iloc[first_row_idx][bal_col]).strip()
                    first_balance = self._to_float(raw_bal)
                    initial_balance = first_balance - first_profit
                except (IndexError, KeyError, TypeError, ValueError) as exc:
                    logger.warning("Could not derive initial balance from CSV: %s", exc)

        snapshots = self._build_snapshots(trades, initial_balance=initial_balance)

        return ParseResult(
            trades=trades,
            positions=[],
            snapshots=snapshots,
            account_info={},
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _detect_delimiter(content: str) -> str:
        """Sniff the delimiter from the first few lines of the CSV."""
        try:
            sample = content[:8192]
            dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
            return dialect.delimiter
        except csv.Error:
            # Fallback: count occurrences of common delimiters in line 1.
            first_line = content.split("\n", 1)[0]
            counts = {
                ",": first_line.count(","),
                "\t": first_line.count("\t"),
                ";": first_line.count(";"),
            }
            return max(counts, key=counts.get)  # type: ignore[arg-type]

    def _resolve_columns(
        self, actual_columns: list[str]
    ) -> dict[str, str | None]:
        """Map canonical column names to actual CSV column headers.

        Returns a dict of ``{canonical_name: actual_column_or_None}``.
        """
        # Build a case-insensitive lookup.
        lower_to_actual: dict[str, str] = {}
        for col in actual_columns:
            lower_to_actual[col.lower()] = col

        resolved: dict[str, str | None] = {}
        for canonical, expected in self._mapping.items():
            # Try exact match first, then case-insensitive.
            if expected in actual_columns:
                resolved[canonical] = expected
            elif expected.lower() in lower_to_actual:
                resolved[canonical] = lower_to_actual[expected.lower()]
            else:
                resolved[canonical] = None

        return resolved

    def _parse_row(
        self,
        row: pd.Series,
        col_map: dict[str, str | None],
        row_idx: int,
        *,
        dayfirst: bool = False,
    ) -> dict[str, Any] | None:
        """Convert one DataFrame row into a trade dict."""

        def _get(canonical: str) -> str:
            col = col_map.get(canonical)
            if col is None:
                return ""
            val = row.get(col)
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return ""
            return str(val).strip()

        symbol = _get("symbol")
        raw_type = _get("type")

        # Skip rows that clearly aren't trades (empty symbol or type).
        if not symbol or not raw_type:
            return None

        try:
            direction = normalize_direction(raw_type)
        except ValueError:
            direction = raw_type.lower()

        asset_class = infer_asset_class(symbol)

        # Parse timestamps flexibly via pandas.
        open_time = self._parse_timestamp(_get("open_time"), dayfirst=dayfirst)
        close_time = self._parse_timestamp(_get("close_time"), dayfirst=dayfirst)

        return {
            "ticket": _get("ticket"),
            "symbol": symbol,
            "direction": direction,
            "asset_class": asset_class,
            "volume": self._to_float(_get("volume")),
            "open_time": open_time,
            "close_time": close_time,
            "open_price": self._to_float(_get("open_price")),
            "close_price": self._to_float(_get("close_price")),
            "commission": self._to_float(_get("commission")),
            "swap": self._to_float(_get("swap")),
            "profit": self._to_float(_get("profit")),
            "source_row": row_idx,
        }

    @staticmethod
    def _build_snapshots(
        trades: list[dict[str, Any]],
        initial_balance: float = 0.0,
    ) -> list[dict[str, Any]]:
        """Build daily balance snapshots from cumulative trade profits.

        This is an approximation used when the CSV does not contain an
        explicit balance column.  The running sum of profit is added to
        *initial_balance* to form the equity curve.

        Args:
            trades:          List of trade dicts (must contain ``close_time``
                             and ``profit`` keys).
            initial_balance: The account balance before the first trade.
                             Defaults to ``0.0`` only when no better value is
                             available.

        Returns:
            List of snapshot dicts with ``date``, ``balance``, ``equity``,
            and ``daily_pnl`` keys.
        """
        daily: dict[str, float] = {}
        running = initial_balance

        # Sort trades by close_time so the running total is chronological.
        sorted_trades = sorted(
            [t for t in trades if t.get("close_time")],
            key=lambda t: t["close_time"],
        )

        for t in sorted_trades:
            profit = t.get("profit", 0.0) or 0.0
            running += profit
            ct = t.get("close_time", "")
            if ct:
                day = str(ct)[:10]
                daily[day] = round(running, 2)

        snapshots: list[dict[str, Any]] = []
        prev_balance = initial_balance
        for d, b in sorted(daily.items()):
            daily_pnl = round(b - prev_balance, 2)
            snapshots.append({
                "date": d,
                "balance": b,
                "equity": b,
                "daily_pnl": daily_pnl,
            })
            prev_balance = b

        return snapshots

    @staticmethod
    def _to_float(value: str) -> float:
        """Safely convert a string value to float."""
        if not value:
            return 0.0
        try:
            cleaned = value.replace(",", "").replace(" ", "").replace("\xa0", "")
            return float(cleaned)
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _parse_timestamp(value: str, *, dayfirst: bool = False) -> str:
        """Parse a timestamp string flexibly and return ISO-format, or the original string.

        Args:
            value:    Raw timestamp string from the CSV.
            dayfirst: If ``True``, parse ambiguous dates as DD/MM/YYYY
                      (European convention) rather than MM/DD/YYYY.
        """
        if not value:
            return ""
        try:
            ts = pd.to_datetime(value, dayfirst=dayfirst)
            return ts.isoformat()
        except (ValueError, TypeError):
            pass
        # Try the opposite dayfirst setting as a fallback.
        try:
            ts = pd.to_datetime(value, dayfirst=not dayfirst)
            return ts.isoformat()
        except (ValueError, TypeError):
            return value
