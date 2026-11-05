from __future__ import annotations

import unittest
from decimal import Decimal

from sima.catalog import (
    is_valid_gtin,
    normalize_gtin,
    normalize_internal_code,
    validate_package_quantity,
)


class CatalogValueTests(unittest.TestCase):
    def test_internal_code_is_trimmed_as_text_and_keeps_leading_zeroes(self) -> None:
        self.assertEqual(normalize_internal_code("  00042  "), "00042")
        self.assertEqual(normalize_internal_code("42"), "42")
        self.assertIsNone(normalize_internal_code("  "))
        self.assertIsNone(normalize_internal_code(None))

    def test_gtin_check_digit_is_verified_without_numeric_coercion(self) -> None:
        self.assertTrue(is_valid_gtin("4006381333931"))
        self.assertTrue(is_valid_gtin("036000291452"))
        self.assertFalse(is_valid_gtin("4006381333932"))
        self.assertFalse(is_valid_gtin("36000291452"))
        self.assertEqual(normalize_gtin(" 4006381333931 "), "4006381333931")
        with self.assertRaisesRegex(ValueError, "gtin_invalid"):
            normalize_gtin("4006381333932")

    def test_package_quantity_uses_exact_finite_decimal(self) -> None:
        self.assertEqual(validate_package_quantity("12.5000"), Decimal("12.5000"))
        self.assertEqual(validate_package_quantity(12), Decimal("12"))
        for value in ("0", "-1", "NaN", "Infinity", 1.25):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_package_quantity(value)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
