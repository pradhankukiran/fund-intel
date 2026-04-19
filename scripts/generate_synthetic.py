#!/usr/bin/env python
"""CLI: generate synthetic MT5 statement for testing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from fund_intel.synthetic.generator import generate_mt5_html

html, metrics = generate_mt5_html()
out = Path(__file__).resolve().parent.parent / "backend" / "test_statement.html"
out.write_text(html)
print(f"Written to {out}")
print(json.dumps(metrics, indent=2))
