"""Normalization helpers for applicant identity fields."""

from __future__ import annotations

import re
import unicodedata


def strip_invisible_chars(value: str) -> str:
    """Remove invisible Unicode format characters (e.g. zero-width space U+200B)."""
    return "".join(ch for ch in value if unicodedata.category(ch) != "Cf")


def normalize_text(value: object) -> str:
    """Normalize arbitrary text by removing invisible chars and trimming whitespace."""
    if not isinstance(value, str):
        return ""
    return strip_invisible_chars(value).strip()


def normalize_name(name: object) -> str:
    """Normalize an applicant name for conservative comparison."""
    cleaned = normalize_text(name).lower()
    return " ".join(cleaned.split())


def normalize_email(email: object) -> str:
    """Normalize an email address (strip zero-width chars, trim, lowercase)."""
    cleaned = normalize_text(email).lower()
    # Remove any internal spaces accidentally introduced by form input
    cleaned = re.sub(r"\s+", "", cleaned)
    return cleaned


def normalize_phone(phone: object) -> str:
    """Normalize a phone number to canonical digits for matching.

    Strips formatting characters, drops leading Indian country code '91' (when 12 digits)
    or trunk '0' (when 11 digits) so '+91 70000 59432', '07000059432', and '70000-59432'
    normalize identically.
    """
    raw = normalize_text(phone)
    if not raw:
        return ""
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return ""
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits
