"""Abstract parser interface for brokerage statement files."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any


class ParseError(ValueError):
    """Raised when a statement file cannot be parsed (malformed, unknown format, etc.)."""


@dataclass
class ParseResult:
    """Container for all data extracted from a single statement file.

    Attributes:
        trades:       List of dicts, each representing one round-trip or
                      individual trade with keys like ticket, symbol,
                      direction, volume, open_time, close_time, open_price,
                      close_price, commission, swap, profit, asset_class,
                      source_row, etc.
        positions:    List of dicts for currently open positions at the time
                      the statement was generated.
        snapshots:    List of dicts with daily balance/equity snapshots,
                      each having at minimum ``date`` and ``balance`` keys.
        account_info: Miscellaneous account-level metadata such as account
                      number, currency, leverage, total deposits, total
                      withdrawals, etc.
    """

    trades: list[dict[str, Any]] = field(default_factory=list)
    positions: list[dict[str, Any]] = field(default_factory=list)
    snapshots: list[dict[str, Any]] = field(default_factory=list)
    account_info: dict[str, Any] = field(default_factory=dict)


class StatementParser(abc.ABC):
    """Abstract base class that every statement parser must implement.

    Subclasses provide a concrete ``parse`` method that ingests raw file
    content (text or binary) and returns a fully-populated ``ParseResult``.
    """

    @abc.abstractmethod
    def parse(self, content: str | bytes, filename: str) -> ParseResult:
        """Parse a statement file and return structured data.

        Args:
            content:  Raw file content — ``str`` for text-based formats
                      (HTML, CSV) or ``bytes`` for binary formats.
            filename: Original filename, used for format-detection heuristics.

        Returns:
            A ``ParseResult`` populated with all data that could be
            extracted from the file.
        """
        ...
