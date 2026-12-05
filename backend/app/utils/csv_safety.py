"""CSV export safety helpers to prevent spreadsheet formula injection."""

from __future__ import annotations


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: object) -> str:
    """Escape a cell value so Excel/LibreOffice/Google Sheets won't evaluate formulas."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text
