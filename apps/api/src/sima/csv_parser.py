"""Synthetic-only, in-memory CSV parsing with explicit caller-provided limits."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Literal

Encoding = Literal["utf-8", "utf-8-sig", "cp1251"]
_ALLOWED_DELIMITERS = (",", ";", "\t", "|")


class CsvParseError(ValueError):
    """A stable, content-free CSV error suitable for a user-facing boundary."""

    def __init__(
        self,
        code: str,
        *,
        record_number: int | None = None,
        column_number: int | None = None,
    ) -> None:
        self.code = code
        self.record_number = record_number
        self.column_number = column_number
        location = ""
        if record_number is not None:
            location += f" record={record_number}"
        if column_number is not None:
            location += f" column={column_number}"
        super().__init__(code + location)


@dataclass(frozen=True, slots=True)
class CsvLimits:
    """Resource budget is mandatory; values are not product defaults."""

    max_file_bytes: int
    max_data_rows: int
    max_columns: int
    max_cell_characters: int

    def __post_init__(self) -> None:
        for name in ("max_file_bytes", "max_columns", "max_cell_characters"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name}_must_be_positive_integer")
        if type(self.max_data_rows) is not int or self.max_data_rows < 0:
            raise ValueError("max_data_rows_must_be_nonnegative_integer")
        if self.max_cell_characters > csv.field_size_limit():
            raise ValueError("max_cell_characters_exceeds_csv_runtime_limit")


@dataclass(frozen=True, slots=True)
class CsvRecord:
    record_number: int
    values: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CsvTable:
    encoding: str
    delimiter: str
    headers: tuple[str, ...]
    records: tuple[CsvRecord, ...]


def _decode(payload: bytes, encoding: Encoding) -> tuple[str, str]:
    if encoding in ("utf-8", "utf-8-sig"):
        codec = "utf-8-sig"
    elif encoding == "cp1251":
        codec = "cp1251"
    else:
        raise CsvParseError("encoding_not_supported")
    try:
        return payload.decode(codec, errors="strict"), codec
    except UnicodeDecodeError:
        raise CsvParseError("encoding_invalid") from None


def _candidate_widths(text: str, delimiter: str) -> list[int] | None:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    widths: list[int] = []
    try:
        for row in reader:
            if not row or (len(row) == 1 and row[0] == ""):
                continue
            widths.append(len(row))
            if len(widths) >= 24:
                break
    except csv.Error:
        return None
    return widths


def _detect_delimiter(text: str) -> str:
    valid: list[str] = []
    for candidate in _ALLOWED_DELIMITERS:
        try:
            widths = _candidate_widths(text, candidate)
        except csv.Error:
            widths = None
        if widths and widths[0] >= 2 and all(width == widths[0] for width in widths):
            valid.append(candidate)
    if len(valid) != 1:
        raise CsvParseError("delimiter_ambiguous")
    return valid[0]


def parse_csv_bytes(
    payload: bytes,
    *,
    limits: CsvLimits,
    encoding: Encoding = "utf-8",
    delimiter: str | None = None,
) -> CsvTable:
    """Parse a bounded CSV byte string without writing, evaluating, or logging content.

    The caller must supply resource limits. Windows-1251 is used only when explicitly
    selected. Formula-like CSV cells remain inert strings and are never evaluated.
    """

    if not isinstance(payload, bytes):
        raise TypeError("payload_must_be_bytes")
    if len(payload) > limits.max_file_bytes:
        raise CsvParseError("file_size_limit_exceeded")
    if not payload:
        raise CsvParseError("file_empty")

    text, resolved_encoding = _decode(payload, encoding)
    if delimiter is None:
        resolved_delimiter = _detect_delimiter(text)
    elif delimiter in _ALLOWED_DELIMITERS:
        resolved_delimiter = delimiter
    else:
        raise CsvParseError("delimiter_not_supported")

    reader = csv.reader(
        io.StringIO(text, newline=""),
        delimiter=resolved_delimiter,
        strict=True,
    )
    try:
        headers_list = next(reader, None)
        if headers_list is None or not headers_list:
            raise CsvParseError("header_missing")
        if len(headers_list) > limits.max_columns:
            raise CsvParseError("column_limit_exceeded", record_number=1)

        normalized_headers: list[str] = []
        for index, header in enumerate(headers_list, start=1):
            if len(header) > limits.max_cell_characters:
                raise CsvParseError(
                    "cell_size_limit_exceeded",
                    record_number=1,
                    column_number=index,
                )
            normalized = header.strip().casefold()
            if not normalized:
                raise CsvParseError("header_missing", record_number=1, column_number=index)
            if normalized in normalized_headers:
                raise CsvParseError("header_duplicate", record_number=1, column_number=index)
            normalized_headers.append(normalized)

        records: list[CsvRecord] = []
        for record_number, row in enumerate(reader, start=2):
            if not row or (len(row) == 1 and row[0] == ""):
                continue
            if len(row) > limits.max_columns:
                raise CsvParseError("column_limit_exceeded", record_number=record_number)
            if len(row) != len(headers_list):
                raise CsvParseError("row_width_mismatch", record_number=record_number)
            for column_number, value in enumerate(row, start=1):
                if len(value) > limits.max_cell_characters:
                    raise CsvParseError(
                        "cell_size_limit_exceeded",
                        record_number=record_number,
                        column_number=column_number,
                    )
            if len(records) >= limits.max_data_rows:
                raise CsvParseError("row_limit_exceeded", record_number=record_number)
            records.append(CsvRecord(record_number=record_number, values=tuple(row)))
    except CsvParseError:
        raise
    except csv.Error:
        raise CsvParseError("csv_malformed") from None

    return CsvTable(
        encoding=resolved_encoding,
        delimiter=resolved_delimiter,
        headers=tuple(headers_list),
        records=tuple(records),
    )
