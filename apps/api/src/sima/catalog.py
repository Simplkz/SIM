"""Small catalog value objects and validation shared by API boundaries."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


_GTIN_LENGTHS = frozenset({8, 12, 13, 14})
_INTERNAL_CODE_MAX_LENGTH = 128


def normalize_internal_code(value: str | None) -> str | None:
    """Trim outer whitespace without numeric coercion or loss of leading zeroes."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("internal_code_must_be_text")
    normalized = value.strip()
    if not normalized:
        return None
    if len(normalized) > _INTERNAL_CODE_MAX_LENGTH:
        raise ValueError("internal_code_too_long")
    return normalized


def is_valid_gtin(value: str | None) -> bool:
    """Validate GTIN-8/12/13/14, including the GS1 check digit."""
    if value is None or not isinstance(value, str):
        return False
    if len(value) not in _GTIN_LENGTHS or not re.fullmatch(r"[0-9]+", value):
        return False
    total = 0
    weight = 3
    for character in reversed(value[:-1]):
        total += int(character) * weight
        weight = 1 if weight == 3 else 3
    return int(value[-1]) == (10 - total % 10) % 10


def normalize_gtin(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("gtin_must_be_text")
    normalized = value.strip()
    if not normalized:
        return None
    if not is_valid_gtin(normalized):
        raise ValueError("gtin_invalid")
    return normalized


def validate_package_quantity(value: Decimal | int | str) -> Decimal:
    """Return an exact finite positive quantity; floats are deliberately rejected."""
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError("package_quantity_must_be_exact_decimal")
    try:
        quantity = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("package_quantity_invalid") from None
    if not quantity.is_finite() or quantity <= 0:
        raise ValueError("package_quantity_must_be_positive_and_finite")
    return quantity
