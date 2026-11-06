"""Versioned, read-only cell/row/error contract shared by file parsers."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Literal, TypeAlias

READ_ONLY_ROW_CONTRACT_VERSION = "1.0"

CellKind: TypeAlias = Literal["empty", "text", "number", "boolean", "date", "error", "formula"]
CellValue: TypeAlias = str | int | float | bool | date | datetime | time | None


class ReadOnlyParseError(ValueError):
    """Stable content-free parse error with one-based source row/column positions."""

    def __init__(
        self,
        code: str,
        *,
        row_number: int | None = None,
        column_number: int | None = None,
    ) -> None:
        self.code = code
        self.row_number = row_number
        self.column_number = column_number
        location = ""
        if row_number is not None:
            location += f" row={row_number}"
        if column_number is not None:
            location += f" column={column_number}"
        super().__init__(code + location)

    @property
    def record_number(self) -> int | None:
        """Compatibility alias for CSV callers; the shared name is row_number."""
        return self.row_number


@dataclass(frozen=True, slots=True)
class ReadOnlyCell:
    """A typed source value; parsing never evaluates formulas or coerces text."""

    kind: CellKind
    value: CellValue


@dataclass(frozen=True, slots=True)
class ReadOnlyRow:
    """A one-based source row containing immutable, typed cells."""

    row_number: int
    cells: tuple[ReadOnlyCell, ...]

    @property
    def record_number(self) -> int:
        """Compatibility alias for CSV callers; the shared name is row_number."""
        return self.row_number


def validate_header_cells(cells: Sequence[ReadOnlyCell]) -> tuple[str, ...]:
    """Validate textual, nonblank, unique headers without normalizing their display."""
    if not cells:
        raise ReadOnlyParseError("header_missing", row_number=1)

    headers: list[str] = []
    seen: set[str] = set()
    for column_number, cell in enumerate(cells, start=1):
        if cell.kind == "empty" or (isinstance(cell.value, str) and not cell.value.strip()):
            raise ReadOnlyParseError(
                "header_missing",
                row_number=1,
                column_number=column_number,
            )
        if cell.kind != "text" or not isinstance(cell.value, str):
            raise ReadOnlyParseError(
                "header_invalid",
                row_number=1,
                column_number=column_number,
            )
        normalized = cell.value.strip().casefold()
        if normalized in seen:
            raise ReadOnlyParseError(
                "header_duplicate",
                row_number=1,
                column_number=column_number,
            )
        seen.add(normalized)
        headers.append(cell.value)
    return tuple(headers)
