from datetime import date

from django.test import SimpleTestCase
from django.utils import translation

from core.localized_dates import format_long_date
from core.templatetags.i18n_extras import long_date


class FormatLongDateTests(SimpleTestCase):
    def test_bangla_zero_padded_bangla_digits_with_comma(self):
        self.assertEqual(
            format_long_date(date(2026, 7, 2), "bn"), "০২ জুলাই, ২০২৬"
        )

    def test_english_zero_padded_with_comma(self):
        self.assertEqual(
            format_long_date(date(2026, 7, 2), "en"), "02 July, 2026"
        )

    def test_two_digit_day_and_other_months(self):
        self.assertEqual(
            format_long_date(date(2026, 12, 15), "bn"), "১৫ ডিসেম্বর, ২০২৬"
        )
        self.assertEqual(
            format_long_date(date(2027, 1, 4), "en"), "04 January, 2027"
        )

    def test_empty_value(self):
        self.assertEqual(format_long_date(None, "bn"), "")

    def test_template_filter_follows_active_language(self):
        with translation.override("bn"):
            self.assertEqual(long_date(date(2026, 7, 2)), "০২ জুলাই, ২০২৬")
        with translation.override("en"):
            self.assertEqual(long_date(date(2026, 7, 2)), "02 July, 2026")
