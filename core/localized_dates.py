"""Localized long-date formatting for public pages.

Bangla pages must show Bangla digits with a zero-padded day and a comma
before the year, e.g. ``০২ জুলাই, ২০২৬``; English pages show
``02 July, 2026``. Django's ``date`` filter with the bn locale renders the
month in Bangla but keeps Latin digits and no comma (``2 জুলাই 2026``),
so registration dates use this helper instead.
"""

from __future__ import annotations

_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

_BN_MONTHS = [
    "জানুয়ারি",
    "ফেব্রুয়ারি",
    "মার্চ",
    "এপ্রিল",
    "মে",
    "জুন",
    "জুলাই",
    "আগস্ট",
    "সেপ্টেম্বর",
    "অক্টোবর",
    "নভেম্বর",
    "ডিসেম্বর",
]

_EN_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def format_long_date(value, language=None):
    """Return ``02 July, 2026`` / ``০২ জুলাই, ২০২৬`` for a date/datetime."""
    if not value:
        return ""
    if language is None:
        from django.utils.translation import get_language

        language = get_language() or ""
    if str(language).startswith("bn"):
        text = f"{value.day:02d} {_BN_MONTHS[value.month - 1]}, {value.year}"
        return text.translate(_BN_DIGITS)
    return f"{value.day:02d} {_EN_MONTHS[value.month - 1]}, {value.year}"
