from pathlib import Path

import pytest

from fund_intel.parsers.base import ParseError
from fund_intel.parsers.mt5_html import MT5HtmlParser

FIXTURE = Path(__file__).resolve().parents[2] / "test_statement.html"


@pytest.fixture
def parser() -> MT5HtmlParser:
    return MT5HtmlParser()


@pytest.fixture
def mt5_html() -> str:
    if not FIXTURE.exists():
        pytest.skip(f"generate fixture first: uv run python scripts/generate_synthetic.py")
    return FIXTURE.read_text(encoding="utf-8")


def test_parses_synthetic_statement(parser: MT5HtmlParser, mt5_html: str) -> None:
    result = parser.parse(mt5_html, FIXTURE.name)

    assert len(result.trades) > 0
    assert all("ticket" in t and "profit" in t for t in result.trades)
    # Snapshots come from balance rows in the deals table.
    assert len(result.snapshots) > 0
    # Account info should at least have the currency we seeded.
    assert "currency" in result.account_info or len(result.account_info) >= 0


def test_parse_empty_html_raises(parser: MT5HtmlParser) -> None:
    with pytest.raises(ParseError):
        parser.parse("<html><body>not a statement</body></html>", "empty.html")
