"""Synthetic-only XLSX parsing using the shared read-only row contract."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time
from io import BytesIO
import math
import posixpath
import re
import zlib
from urllib.parse import unquote, urlsplit
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook

from sima.tabular_contract import (
    ReadOnlyCell,
    ReadOnlyParseError,
    ReadOnlyRow,
    validate_header_cells,
)


XlsxParseError = ReadOnlyParseError


@dataclass(frozen=True, slots=True)
class XlsxLimits:
    """Every resource budget is explicit; these are not product defaults."""

    max_file_bytes: int
    max_archive_entries: int
    max_uncompressed_bytes: int
    max_member_bytes: int
    max_compression_ratio: int
    max_sheets: int
    max_rows: int
    max_columns: int
    max_cells_per_sheet: int
    max_cells_total: int
    max_shared_strings: int
    max_cell_characters: int
    max_xml_depth: int

    def __post_init__(self) -> None:
        for name in (
            "max_file_bytes",
            "max_archive_entries",
            "max_uncompressed_bytes",
            "max_member_bytes",
            "max_compression_ratio",
            "max_sheets",
            "max_rows",
            "max_columns",
            "max_cells_per_sheet",
            "max_cells_total",
            "max_shared_strings",
            "max_cell_characters",
            "max_xml_depth",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name}_must_be_positive_integer")
        if self.max_member_bytes > self.max_uncompressed_bytes:
            raise ValueError("max_member_bytes_exceeds_total_uncompressed_limit")


@dataclass(frozen=True, slots=True)
class XlsxSheetInfo:
    name: str
    state: str


XlsxCell = ReadOnlyCell
XlsxRow = ReadOnlyRow


@dataclass(frozen=True, slots=True)
class _SheetStats:
    path: str
    name: str
    state: str
    max_row: int
    max_column: int
    cells: int


@dataclass(frozen=True, slots=True)
class _Outline:
    sheets: tuple[XlsxSheetInfo, ...]
    stats_by_name: dict[str, _SheetStats]


_COORDINATE = re.compile(r"^([A-Z]{1,3})([1-9][0-9]*)$")
_REQUIRED_PARTS = {
    "[Content_Types].xml",
    "_rels/.rels",
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
}
_ALLOWED_COMPRESSION = {ZIP_STORED, ZIP_DEFLATED}
_BLOCKED_PATHS = (
    "xl/externallinks/",
    "xl/activex/",
    "xl/embeddings/",
    "xl/oleobjects/",
    "xl/querytables/",
    "xl/pivotcache/",
    "customui/",
)


def _error(
    code: str,
    *,
    row_number: int | None = None,
    column_number: int | None = None,
) -> XlsxParseError:
    return XlsxParseError(code, row_number=row_number, column_number=column_number)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _safe_member_name(name: str) -> str:
    if not name or "\\" in name or name.startswith("/"):
        raise _error("archive_path_invalid")
    path = name[:-1] if name.endswith("/") else name
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise _error("archive_path_invalid")
    return path


def _archive(payload: bytes, limits: XlsxLimits) -> tuple[ZipFile, set[str]]:
    if not isinstance(payload, bytes):
        raise TypeError("payload_must_be_bytes")
    if len(payload) > limits.max_file_bytes:
        raise _error("file_size_limit_exceeded")
    if not payload:
        raise _error("file_empty")

    try:
        archive = ZipFile(BytesIO(payload), "r")
        infos = archive.infolist()
    except (BadZipFile, OSError, ValueError, OverflowError):
        raise _error("archive_invalid") from None

    names: set[str] = set()
    folded_names: set[str] = set()
    total_actual = 0
    try:
        if len(infos) > limits.max_archive_entries:
            raise _error("archive_entry_limit_exceeded")
        if sum(info.file_size for info in infos) > limits.max_uncompressed_bytes:
            raise _error("archive_uncompressed_limit_exceeded")

        for info in infos:
            safe_name = _safe_member_name(info.filename)
            folded = safe_name.casefold()
            if folded in folded_names:
                raise _error("archive_duplicate_part")
            folded_names.add(folded)
            names.add(safe_name)

            lower_name = safe_name.casefold()
            if lower_name == "xl/vbaproject.bin" or any(
                lower_name.startswith(prefix) for prefix in _BLOCKED_PATHS
            ):
                raise _error("active_content_not_supported")
            if lower_name == "xl/connections.xml":
                raise _error("active_content_not_supported")
            if info.flag_bits & 0x1:
                raise _error("encrypted_archive_not_supported")
            if info.compress_type not in _ALLOWED_COMPRESSION:
                raise _error("archive_compression_not_supported")
            if info.file_size < 0 or info.compress_size < 0:
                raise _error("archive_invalid")
            if info.file_size > limits.max_member_bytes:
                raise _error("archive_member_limit_exceeded")
            if info.compress_size == 0:
                if info.file_size:
                    raise _error("archive_ratio_limit_exceeded")
            elif info.file_size / info.compress_size > limits.max_compression_ratio:
                raise _error("archive_ratio_limit_exceeded")

            try:
                with archive.open(info, "r") as member:
                    member_actual = 0
                    while True:
                        chunk = member.read(64 * 1024)
                        if not chunk:
                            break
                        member_actual += len(chunk)
                        total_actual += len(chunk)
                        if member_actual > limits.max_member_bytes:
                            raise _error("archive_member_limit_exceeded")
                        if total_actual > limits.max_uncompressed_bytes:
                            raise _error("archive_uncompressed_limit_exceeded")
                if member_actual != info.file_size:
                    raise _error("archive_size_mismatch")
            except XlsxParseError:
                raise
            except (BadZipFile, OSError, RuntimeError, EOFError, ValueError, zlib.error):
                raise _error("archive_integrity_failed") from None

        missing = _REQUIRED_PARTS - names
        if missing:
            raise _error("xlsx_required_part_missing")
        return archive, names
    except Exception:
        archive.close()
        raise


def _scan_xml_safety(archive: ZipFile, path: str, limits: XlsxLimits) -> None:
    stack = []
    try:
        with archive.open(path, "r") as source:
            for event, element in SafeET.iterparse(
                source,
                events=("start", "end"),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            ):
                if event == "start":
                    stack.append(element)
                    if len(stack) > limits.max_xml_depth:
                        raise _error("xml_depth_limit_exceeded")
                    tag = _local_name(element.tag)
                    if path.casefold().endswith(".rels") and tag == "Relationship":
                        if element.attrib.get("TargetMode", "").casefold() == "external":
                            raise _error("external_relationship_not_supported")
                    if path == "[Content_Types].xml" and tag in {"Default", "Override"}:
                        content_type = element.attrib.get("ContentType", "").casefold()
                        if any(
                            marker in content_type
                            for marker in (
                                "macroenabled",
                                "vbaproject",
                                "oleobject",
                                "activex",
                                "externallink",
                            )
                        ):
                            raise _error("active_content_not_supported")
                else:
                    if len(stack) > 1:
                        stack[-2].remove(element)
                    element.clear()
                    stack.pop()
    except XlsxParseError:
        raise
    except (DefusedXmlException, SafeET.ParseError, BadZipFile, OSError, ValueError):
        raise _error("xml_invalid_or_unsafe") from None


def _column_number(letters: str) -> int:
    value = 0
    for character in letters:
        value = value * 26 + ord(character) - ord("A") + 1
    return value


def _coordinate(reference: str) -> tuple[int, int]:
    match = _COORDINATE.fullmatch(reference)
    if match is None:
        raise _error("cell_coordinate_invalid")
    column = _column_number(match.group(1))
    row = int(match.group(2))
    if column > 16_384 or row > 1_048_576:
        raise _error("cell_coordinate_invalid")
    return row, column


def _scan_worksheet(
    archive: ZipFile,
    path: str,
    limits: XlsxLimits,
    shared_string_count: int,
) -> tuple[int, int, int]:
    stack = []
    current_row = 0
    last_row = 0
    last_column = 0
    max_row = 0
    max_column = 0
    cell_count = 0
    current_cell_type: str | None = None
    try:
        with archive.open(path, "r") as source:
            for event, element in SafeET.iterparse(
                source,
                events=("start", "end"),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            ):
                tag = _local_name(element.tag)
                if event == "start":
                    stack.append(element)
                    if len(stack) > limits.max_xml_depth:
                        raise _error("xml_depth_limit_exceeded")
                    if tag == "row":
                        raw_row = element.attrib.get("r")
                        if raw_row is None or not raw_row.isdigit():
                            raise _error("row_coordinate_invalid")
                        current_row = int(raw_row)
                        if current_row <= last_row:
                            raise _error("row_order_invalid")
                        if current_row > limits.max_rows:
                            raise _error("row_limit_exceeded", row_number=current_row)
                        last_row = current_row
                        last_column = 0
                        max_row = max(max_row, current_row)
                    elif tag == "c":
                        current_cell_type = element.attrib.get("t")
                        reference = element.attrib.get("r")
                        if reference is None:
                            raise _error("cell_coordinate_invalid")
                        cell_row, cell_column = _coordinate(reference)
                        if current_row == 0 or cell_row != current_row:
                            raise _error("cell_coordinate_invalid", row_number=cell_row)
                        if cell_column <= last_column:
                            raise _error("cell_order_invalid", row_number=cell_row)
                        if cell_column > limits.max_columns:
                            raise _error("column_limit_exceeded", row_number=cell_row)
                        last_column = cell_column
                        max_column = max(max_column, cell_column)
                        cell_count += 1
                        if cell_count > limits.max_cells_per_sheet:
                            raise _error("sheet_cell_limit_exceeded", row_number=cell_row)
                else:
                    if tag == "c":
                        text_length = sum(len(value) for value in element.itertext())
                        if text_length > limits.max_cell_characters:
                            raise _error("cell_size_limit_exceeded", row_number=current_row)
                        if current_cell_type == "s":
                            value_element = next(
                                (child for child in element if _local_name(child.tag) == "v"),
                                None,
                            )
                            raw_index = (
                                value_element.text.strip()
                                if value_element is not None and value_element.text is not None
                                else ""
                            )
                            if not raw_index.isascii() or not raw_index.isdigit():
                                raise _error("shared_string_index_invalid", row_number=current_row)
                            if int(raw_index) >= shared_string_count:
                                raise _error("shared_string_index_invalid", row_number=current_row)
                        if len(stack) > 1:
                            stack[-2].remove(element)
                        element.clear()
                        current_cell_type = None
                    elif tag == "row":
                        if len(stack) > 1:
                            stack[-2].remove(element)
                        element.clear()
                        current_row = 0
                    stack.pop()
    except XlsxParseError:
        raise
    except (DefusedXmlException, SafeET.ParseError, BadZipFile, OSError, ValueError):
        raise _error("worksheet_xml_invalid_or_unsafe") from None
    return max_row, max_column, cell_count


def _scan_shared_strings(archive: ZipFile, path: str, limits: XlsxLimits) -> int:
    stack = []
    count = 0
    try:
        with archive.open(path, "r") as source:
            for event, element in SafeET.iterparse(
                source,
                events=("start", "end"),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            ):
                tag = _local_name(element.tag)
                if event == "start":
                    stack.append(element)
                    if len(stack) > limits.max_xml_depth:
                        raise _error("xml_depth_limit_exceeded")
                else:
                    if tag == "si":
                        count += 1
                        if count > limits.max_shared_strings:
                            raise _error("shared_string_limit_exceeded")
                        if sum(len(value) for value in element.itertext()) > limits.max_cell_characters:
                            raise _error("cell_size_limit_exceeded")
                        if len(stack) > 1:
                            stack[-2].remove(element)
                        element.clear()
                    stack.pop()
    except XlsxParseError:
        raise
    except (DefusedXmlException, SafeET.ParseError, BadZipFile, OSError, ValueError):
        raise _error("shared_strings_xml_invalid_or_unsafe") from None
    return count


def _safe_xml_part(archive: ZipFile, path: str, limits: XlsxLimits):
    try:
        info = archive.getinfo(path)
        if info.file_size > limits.max_member_bytes:
            raise _error("archive_member_limit_exceeded")
        with archive.open(path, "r") as source:
            data = source.read(limits.max_member_bytes + 1)
        if len(data) > limits.max_member_bytes:
            raise _error("archive_member_limit_exceeded")
        return SafeET.fromstring(
            data,
            forbid_dtd=True,
            forbid_entities=True,
            forbid_external=True,
        )
    except XlsxParseError:
        raise
    except (DefusedXmlException, SafeET.ParseError, BadZipFile, OSError, ValueError, KeyError):
        raise _error("xml_invalid_or_unsafe") from None


def _resolve_internal_target(base: str, target: str) -> str:
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or "\\" in target:
        raise _error("relationship_target_invalid")
    decoded = unquote(parsed.path)
    if decoded.startswith("/"):
        resolved = posixpath.normpath(decoded.lstrip("/"))
    else:
        resolved = posixpath.normpath(posixpath.join(base, decoded))
    if any(part == ".." for part in decoded.split("/")):
        raise _error("relationship_target_invalid")
    if resolved in ("", ".", "..") or resolved.startswith("../"):
        raise _error("relationship_target_invalid")
    return resolved


def _read_outline(
    archive: ZipFile, names: set[str], limits: XlsxLimits
) -> tuple[tuple[XlsxSheetInfo, ...], dict[str, _SheetStats]]:
    workbook_root = _safe_xml_part(archive, "xl/workbook.xml", limits)
    rels_root = _safe_xml_part(archive, "xl/_rels/workbook.xml.rels", limits)
    relationships = {}
    relationship_namespace = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    for element in rels_root.iter():
        if _local_name(element.tag) == "Relationship":
            rel_id = element.attrib.get("Id")
            target = element.attrib.get("Target")
            relation_type = element.attrib.get("Type", "")
            mode = element.attrib.get("TargetMode", "").casefold()
            if not rel_id or not target or mode == "external":
                raise _error("external_relationship_not_supported")
            relationships[rel_id] = (target, relation_type)

    sheets = []
    folded_names = set()
    sheet_paths = set()
    stats_by_name: dict[str, _SheetStats] = {}
    for element in workbook_root.iter():
        if _local_name(element.tag) != "sheet":
            continue
        name = element.attrib.get("name")
        state = element.attrib.get("state", "visible")
        rel_id = element.attrib.get(relationship_namespace)
        if not name or state not in {"visible", "hidden", "veryHidden"}:
            raise _error("workbook_sheet_metadata_invalid")
        folded = name.casefold()
        if folded in folded_names:
            raise _error("workbook_sheet_duplicate")
        folded_names.add(folded)
        relationship = relationships.get(rel_id or "")
        if relationship is None:
            raise _error("workbook_sheet_relationship_missing")
        target, relation_type = relationship
        if not relation_type.endswith("/worksheet"):
            raise _error("sheet_type_not_supported")
        path = _resolve_internal_target("xl", target)
        if path not in names:
            raise _error("workbook_sheet_part_missing")
        if path in sheet_paths:
            raise _error("workbook_sheet_part_duplicate")
        sheet_paths.add(path)
        sheets.append(XlsxSheetInfo(name=name, state=state))
        stats_by_name[name] = _SheetStats(path, name, state, 0, 0, 0)
        if len(sheets) > limits.max_sheets:
            raise _error("sheet_limit_exceeded")

    if not sheets:
        raise _error("workbook_has_no_worksheets")

    shared_string_count = (
        _scan_shared_strings(archive, "xl/sharedStrings.xml", limits)
        if "xl/sharedStrings.xml" in names
        else 0
    )
    total_cells = 0
    for sheet in sheets:
        current = stats_by_name[sheet.name]
        max_row, max_column, cell_count = _scan_worksheet(
            archive, current.path, limits, shared_string_count
        )
        total_cells += cell_count
        if total_cells > limits.max_cells_total:
            raise _error("workbook_cell_limit_exceeded")
        stats_by_name[sheet.name] = _SheetStats(
            current.path,
            current.name,
            current.state,
            max_row,
            max_column,
            cell_count,
        )

    return tuple(sheets), stats_by_name


def _preflight(payload: bytes, limits: XlsxLimits) -> _Outline:
    archive, names = _archive(payload, limits)
    try:
        xml_parts = sorted(
            name for name in names if name.casefold().endswith((".xml", ".rels"))
        )
        for path in xml_parts:
            _scan_xml_safety(archive, path, limits)
        sheets, stats_by_name = _read_outline(archive, names, limits)
        return _Outline(sheets, stats_by_name)
    finally:
        archive.close()


def inspect_xlsx_bytes(payload: bytes, *, limits: XlsxLimits) -> tuple[XlsxSheetInfo, ...]:
    """Validate a workbook and return sheet choices without selecting one."""

    return _preflight(payload, limits).sheets


def _cell_value(cell) -> XlsxCell:
    if cell.data_type == "f":
        # Formula text and any cached result are not accepted as verified data.
        return XlsxCell("formula", None)
    value = cell.value
    if value is None:
        return XlsxCell("empty", None)
    if cell.data_type == "e":
        return XlsxCell("error", value if isinstance(value, str) else None)
    if isinstance(value, bool):
        return XlsxCell("boolean", value)
    if isinstance(value, (datetime, date, time)):
        return XlsxCell("date", value)
    if isinstance(value, int):
        return XlsxCell("number", value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _error("cell_value_not_supported")
        return XlsxCell("number", value)
    if isinstance(value, str):
        return XlsxCell("text", value)
    raise _error("cell_value_not_supported")


def _iter_rows(
    payload: bytes,
    sheet_name: str,
    stats: _SheetStats,
    limits: XlsxLimits,
) -> Iterator[XlsxRow]:
    if stats.state != "visible":
        raise _error("hidden_sheet_not_selectable")
    workbook = None
    try:
        workbook = load_workbook(
            BytesIO(payload),
            read_only=True,
            data_only=False,
            keep_links=False,
            keep_vba=False,
        )
        worksheet = workbook[sheet_name]
        # Do not trust worksheet dimension metadata; preflight derived bounded
        # extents from validated cell references before this library call.
        worksheet.reset_dimensions()
        if stats.max_row == 0 or stats.max_column == 0:
            raise _error("header_missing", row_number=1)
        for row_number, cells in enumerate(
            worksheet.iter_rows(
                min_row=1,
                max_row=stats.max_row,
                max_col=stats.max_column,
            ),
            start=1,
        ):
            values = tuple(_cell_value(cell) for cell in cells)
            for column_number, cell in enumerate(values, start=1):
                if isinstance(cell.value, str) and len(cell.value) > limits.max_cell_characters:
                    raise _error(
                        "cell_size_limit_exceeded",
                        row_number=row_number,
                        column_number=column_number,
                    )
            if row_number == 1:
                validate_header_cells(values)
            yield ReadOnlyRow(row_number, values)
    except XlsxParseError:
        raise
    except (KeyError, BadZipFile, OSError, RuntimeError, ValueError, TypeError):
        raise _error("xlsx_read_failed") from None
    finally:
        if workbook is not None:
            workbook.close()


def parse_xlsx_bytes(
    payload: bytes,
    *,
    limits: XlsxLimits,
    sheet_name: str | None,
) -> Iterator[XlsxRow]:
    """Return shared ReadOnlyRow values from one explicitly selected visible worksheet.

    The complete archive and XML preflight runs before openpyxl receives the
    payload. Rows, including the source header at row 1, are yielded incrementally;
    callers must not collect unbounded results in memory. Formula cells are marked
    and their values are discarded.
    """

    outline = _preflight(payload, limits)
    if sheet_name is None:
        raise _error("sheet_selection_required")
    if not isinstance(sheet_name, str) or not sheet_name:
        raise _error("sheet_name_invalid")
    stats = outline.stats_by_name.get(sheet_name)
    if stats is None:
        raise _error("sheet_not_found")
    if stats.state != "visible":
        raise _error("hidden_sheet_not_selectable")
    return _iter_rows(payload, sheet_name, stats, limits)
