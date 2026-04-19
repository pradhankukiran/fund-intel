"""Parser for MetaTrader 5 HTML account statements."""

from __future__ import annotations

import logging
import re
from datetime import date, datetime
from typing import Any

from bs4 import BeautifulSoup, Tag

from .base import ParseError, ParseResult, StatementParser
from .normalizer import infer_asset_class, normalize_direction

logger = logging.getLogger(__name__)


class MT5HtmlParser(StatementParser):
    """Parse MT5 HTML statements exported via the terminal's report feature.

    MT5 HTML reports contain several sections (tables) — most notably
    *Deals* and *Orders*.  Only the **Deals** table is parsed because it
    contains the authoritative execution records with commissions, swaps,
    and realised P/L.

    Deals of type ``"balance"`` are treated as deposits/withdrawals and
    recorded in ``account_info`` rather than the trades list.
    """

    # Column names as they appear in a typical MT5 HTML statement.
    _DEAL_COLUMNS: list[str] = [
        "time",
        "deal",
        "symbol",
        "type",
        "direction",
        "volume",
        "price",
        "order",
        "commission",
        "fee",
        "swap",
        "profit",
        "balance",
        "comment",
    ]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(self, content: str | bytes, filename: str) -> ParseResult:
        """Parse an MT5 HTML statement.

        Args:
            content:  Raw HTML content (str or bytes).
            filename: Original filename (unused but part of the interface).

        Returns:
            Populated ``ParseResult``.
        """
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="replace")

        soup = BeautifulSoup(content, "lxml")
        deals_rows = self._extract_deals_rows(soup)

        trades: list[dict[str, Any]] = []
        deposits: float = 0.0
        withdrawals: float = 0.0
        balance_series: dict[date, float] = {}

        # Collect entry deals keyed by order ticket so we can pair them
        # with the corresponding exit deal to form round-trip trades.
        entry_deals: dict[str, dict[str, Any]] = {}

        for row_idx, row in enumerate(deals_rows):
            parsed = self._parse_deal_row(row, row_idx)
            if parsed is None:
                continue

            deal_type = parsed.get("type", "").lower()

            # --- Balance operations (deposits / withdrawals) -----------
            if deal_type == "balance":
                profit_val = parsed.get("profit", 0.0)
                if profit_val >= 0:
                    deposits += profit_val
                else:
                    withdrawals += abs(profit_val)

                # Track running balance for snapshots.
                bal = parsed.get("balance")
                ts = parsed.get("time")
                if bal is not None and ts is not None:
                    try:
                        day = self._to_datetime(ts).date() if isinstance(ts, str) else ts.date()
                        balance_series[day] = bal
                    except ValueError:
                        logger.warning(
                            "Skipping balance snapshot with unparseable timestamp: %r (row %d)",
                            ts,
                            row_idx,
                        )
                continue

            # --- Regular buy/sell deals --------------------------------
            order_ticket = str(parsed.get("order", ""))

            # Track running balance for snapshots (only when balance is nonzero,
            # since entry deal rows have an empty balance field).
            bal = parsed.get("balance")
            ts = parsed.get("time")
            if bal and bal != 0.0 and ts is not None:
                try:
                    day = self._to_datetime(ts).date() if isinstance(ts, str) else ts.date()
                    balance_series[day] = bal
                except ValueError:
                    logger.warning(
                        "Skipping deal snapshot with unparseable timestamp: %r (row %d)",
                        ts,
                        row_idx,
                    )

            # If we already have an entry with the same order ticket,
            # this deal is the exit side — build a round-trip trade.
            if order_ticket and order_ticket in entry_deals:
                entry = entry_deals.pop(order_ticket)
                try:
                    trade = self._build_trade(entry, parsed)
                    trades.append(trade)
                except ValueError as exc:
                    logger.warning(
                        "Skipping trade due to timestamp error (row %d): %s", row_idx, exc
                    )
            else:
                # First leg — store as potential entry.
                if order_ticket:
                    entry_deals[order_ticket] = parsed

        # Any remaining unmatched entry deals are still-open positions
        # (or single-sided records).  Expose them as positions.
        positions: list[dict[str, Any]] = []
        for _ticket, entry in entry_deals.items():
            try:
                positions.append(self._entry_to_position(entry))
            except ValueError as exc:
                logger.warning(
                    "Skipping position due to timestamp error (ticket %s): %s", _ticket, exc
                )

        # Build daily snapshots sorted chronologically.
        sorted_balances = sorted(balance_series.items())
        snapshots: list[dict[str, Any]] = []
        prev_balance = 0.0
        for d, b in sorted_balances:
            daily_pnl = b - prev_balance if prev_balance else 0.0
            snapshots.append(
                {
                    "date": d.isoformat(),
                    "equity": b,
                    "balance": b,
                    "daily_pnl": round(daily_pnl, 2),
                }
            )
            prev_balance = b

        account_info: dict[str, Any] = {
            "total_deposits": round(deposits, 2),
            "total_withdrawals": round(withdrawals, 2),
        }

        # Try to extract account number from the page title or header.
        acct_num = self._extract_account_number(soup)
        if acct_num:
            account_info["account_number"] = acct_num

        if not trades and not positions:
            raise ParseError(
                "no deals or open positions found — not a recognizable MT5 HTML statement"
            )

        return ParseResult(
            trades=trades,
            positions=positions,
            snapshots=snapshots,
            account_info=account_info,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_deals_rows(self, soup: BeautifulSoup) -> list[Tag]:
        """Locate the Deals table and return its data rows (excluding header/footer)."""
        # Strategy 1: Find a header row that contains the text "Deals".
        deals_table: Tag | None = None

        for tag in soup.find_all(["td", "th", "div", "b", "span"]):
            if tag.get_text(strip=True).lower() == "deals":
                # Walk up to the nearest <table>.
                parent_table = tag.find_parent("table")
                if parent_table:
                    deals_table = parent_table
                    break

        # Strategy 2: Look for tables with class "pointed" (common in MT5).
        if deals_table is None:
            for tbl in soup.find_all("table", class_="pointed"):
                header_text = tbl.get_text(" ", strip=True).lower()
                if "deal" in header_text and "order" not in header_text[:20]:
                    deals_table = tbl
                    break

        # Strategy 3: First large table as last resort.
        if deals_table is None:
            tables = soup.find_all("table")
            for tbl in tables:
                rows = tbl.find_all("tr")
                if len(rows) > 3:
                    deals_table = tbl
                    break

        if deals_table is None:
            return []

        all_rows = deals_table.find_all("tr")
        # Skip header row(s) and summary/footer rows.
        # The first row with all <th> cells is a header; the last row
        # often contains totals.
        data_rows: list[Tag] = []
        for row in all_rows:
            cells = row.find_all(["td", "th"])
            # Skip pure-header rows.
            if all(c.name == "th" for c in cells):
                continue
            # Skip rows with very few cells (separators, section labels).
            if len(cells) < 6:
                continue
            data_rows.append(row)

        # Drop the last row if it looks like a totals row (no timestamp).
        if data_rows:
            first_cell_text = data_rows[-1].find("td")
            if first_cell_text and not re.search(
                r"\d{4}\.\d{2}\.\d{2}", first_cell_text.get_text(strip=True)
            ):
                data_rows = data_rows[:-1]

        return data_rows

    def _parse_deal_row(self, row: Tag, row_idx: int) -> dict[str, Any] | None:
        """Parse a single <tr> from the Deals table into a dict."""
        cells = row.find_all("td")
        if len(cells) < len(self._DEAL_COLUMNS):
            # Pad with empty strings so zip doesn't silently drop values.
            cell_texts = [c.get_text(strip=True) for c in cells]
            cell_texts.extend([""] * (len(self._DEAL_COLUMNS) - len(cells)))
        else:
            cell_texts = [c.get_text(strip=True) for c in cells[: len(self._DEAL_COLUMNS)]]

        raw = dict(zip(self._DEAL_COLUMNS, cell_texts, strict=False))

        # Skip rows that don't have a meaningful type.
        raw_type = raw.get("type", "").strip().lower()
        if not raw_type:
            return None

        parsed: dict[str, Any] = {
            "time": raw["time"],
            "deal": raw["deal"],
            "symbol": raw["symbol"],
            "type": raw_type,
            "direction": raw.get("direction", ""),
            "volume": self._to_float(raw.get("volume")),
            "price": self._to_float(raw.get("price")),
            "order": raw.get("order", ""),
            "commission": self._to_float(raw.get("commission")),
            "fee": self._to_float(raw.get("fee")),
            "swap": self._to_float(raw.get("swap")),
            "profit": self._to_float(raw.get("profit")),
            "balance": self._to_float(raw.get("balance")),
            "comment": raw.get("comment", ""),
            "source_row": row_idx,
        }
        return parsed

    def _build_trade(self, entry: dict[str, Any], exit_: dict[str, Any]) -> dict[str, Any]:
        """Combine an entry deal and exit deal into a single round-trip trade."""
        symbol = entry.get("symbol") or exit_.get("symbol") or ""
        entry_type = entry.get("type", "").lower()

        # The entry side determines the direction: if the entry is a
        # "buy", the trade direction is long.
        direction = normalize_direction(entry_type)
        asset_class = infer_asset_class(symbol)

        open_time_raw = entry.get("time", "")
        close_time_raw = exit_.get("time", "")
        open_time = (
            self._to_datetime(open_time_raw) if isinstance(open_time_raw, str) else open_time_raw
        )
        close_time = (
            self._to_datetime(close_time_raw) if isinstance(close_time_raw, str) else close_time_raw
        )

        return {
            "ticket": entry.get("order", entry.get("deal", "")),
            "symbol": symbol,
            "direction": direction,
            "asset_class": asset_class,
            "volume": entry.get("volume", 0.0),
            "open_time": open_time,
            "close_time": close_time,
            "open_price": entry.get("price", 0.0),
            "close_price": exit_.get("price", 0.0),
            "commission": round(
                (entry.get("commission", 0.0) or 0.0) + (exit_.get("commission", 0.0) or 0.0),
                2,
            ),
            "fee": round(
                (entry.get("fee", 0.0) or 0.0) + (exit_.get("fee", 0.0) or 0.0),
                2,
            ),
            "swap": round(
                (entry.get("swap", 0.0) or 0.0) + (exit_.get("swap", 0.0) or 0.0),
                2,
            ),
            "profit": exit_.get("profit", 0.0),
            "source_row": entry.get("source_row"),
            "entry_deal": entry.get("deal", ""),
            "exit_deal": exit_.get("deal", ""),
        }

    @staticmethod
    def _entry_to_position(entry: dict[str, Any]) -> dict[str, Any]:
        """Convert an unmatched entry deal into a position dict."""
        symbol = entry.get("symbol", "")
        entry_type = entry.get("type", "").lower()
        try:
            direction = normalize_direction(entry_type)
        except ValueError:
            direction = entry_type

        open_time_raw = entry.get("time", "")
        open_time = (
            MT5HtmlParser._to_datetime(open_time_raw)
            if isinstance(open_time_raw, str)
            else open_time_raw
        )

        return {
            "ticket": entry.get("order", entry.get("deal", "")),
            "symbol": symbol,
            "direction": direction,
            "asset_class": infer_asset_class(symbol),
            "volume": entry.get("volume", 0.0),
            "open_time": open_time,
            "open_price": entry.get("price", 0.0),
            "commission": entry.get("commission", 0.0),
            "swap": entry.get("swap", 0.0),
            "source_row": entry.get("source_row"),
        }

    @staticmethod
    def _extract_account_number(soup: BeautifulSoup) -> str | None:
        """Try to pull the account number from the page header."""
        # Common pattern: "Account: 12345678" in a <td> or <div>.
        for tag in soup.find_all(["td", "div", "span", "b"]):
            text = tag.get_text(strip=True)
            m = re.search(r"[Aa]ccount\s*[:#]?\s*(\d{5,})", text)
            if m:
                return m.group(1)
        # Check <title> tag.
        title = soup.find("title")
        if title:
            m = re.search(r"(\d{5,})", title.get_text())
            if m:
                return m.group(1)
        return None

    @staticmethod
    def _to_float(value: Any) -> float:
        """Safely convert a cell value to float, returning 0.0 on failure."""
        if value is None:
            return 0.0
        try:
            # Remove spaces and non-breaking spaces.
            cleaned = str(value).replace("\xa0", "").replace(" ", "").replace(",", "")
            return float(cleaned) if cleaned else 0.0
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _to_datetime(value: str) -> datetime:
        """Parse an MT5 timestamp string into a datetime object.

        MT5 uses formats like ``2024.01.15 09:30:00`` or ``2024.01.15 09:30``.

        Raises:
            ValueError: If *value* does not match any known MT5 timestamp
                        format.  Callers should handle this explicitly rather
                        than silently accepting a bogus epoch date.
        """
        for fmt in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y.%m.%d"):
            try:
                return datetime.strptime(value.strip(), fmt)
            except ValueError:
                continue
        raise ValueError(
            f"Unable to parse MT5 timestamp: {value!r}. Expected format like '2024.01.15 09:30:00'."
        )
