from __future__ import annotations

from io import BytesIO
import re
import struct
import time
import tracemalloc
import unittest
import warnings
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook

from sima.tabular_contract import ReadOnlyCell, ReadOnlyRow

from sima.xlsx_parser import (
    XlsxLimits,
    XlsxParseError,
    inspect_xlsx_bytes,
    parse_xlsx_bytes,
)


def limits(**overrides) -> XlsxLimits:
    values = {
        "max_file_bytes": 4 * 1024 * 1024,
        "max_archive_entries": 128,
        "max_uncompressed_bytes": 32 * 1024 * 1024,
        "max_member_bytes": 16 * 1024 * 1024,
        "max_compression_ratio": 1000,
        "max_sheets": 8,
        "max_rows": 100_001,
        "max_columns": 32,
        "max_cells_per_sheet": 300_000,
        "max_cells_total": 500_000,
        "max_shared_strings": 200_000,
        "max_cell_characters": 1024,
        "max_xml_depth": 128,
    }
    values.update(overrides)
    return XlsxLimits(**values)


def workbook_bytes(
    *,
    second_sheet: bool = False,
    hidden: bool = False,
    header: tuple[str, ...] = ("sku", "quantity"),
) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Синтетика"
    sheet.append(list(header))
    sheet.append(["SYN-001", 4])
    sheet["B3"] = "=2+2"
    if second_sheet or hidden:
        other = workbook.create_sheet("Другая")
        other.append(["only"])
        other.append(["SYN-OTHER"])
    if hidden:
        sheet.sheet_state = "hidden"
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def corrupt_member_data(payload: bytes, member_name: str) -> bytes:
    result = bytearray(payload)
    with ZipFile(BytesIO(payload), "r") as archive:
        info = archive.getinfo(member_name)
    offset = info.header_offset
    name_length = struct.unpack_from("<H", result, offset + 26)[0]
    extra_length = struct.unpack_from("<H", result, offset + 28)[0]
    data_start = offset + 30 + name_length + extra_length
    if info.compress_size < 4:
        raise AssertionError("synthetic ZIP member is too small")
    result[data_start + info.compress_size // 2] ^= 0x20
    return bytes(result)


def zip_parts(payload: bytes) -> dict[str, bytes]:
    with ZipFile(BytesIO(payload), "r") as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def rewrite_zip(payload: bytes, replacements: dict[str, bytes], extras: dict[str, bytes] | None = None) -> bytes:
    output = BytesIO()
    with ZipFile(BytesIO(payload), "r") as source, ZipFile(
        output, "w", compression=ZIP_DEFLATED
    ) as target:
        for name in source.namelist():
            if name not in replacements:
                target.writestr(name, source.read(name))
        for name, content in replacements.items():
            target.writestr(name, content)
        for name, content in (extras or {}).items():
            target.writestr(name, content)
    return output.getvalue()




def shared_string_workbook(*, cell_index: int, values: tuple[str, ...]) -> bytes:
    payload = workbook_bytes()
    sheet = zip_parts(payload)["xl/worksheets/sheet1.xml"]
    replacement = f'<c r="A1" t="s"><v>{cell_index}</v></c>'.encode()
    sheet, substitutions = re.subn(
        rb'<c r="A1"[^>]*>.*?</c>',
        replacement,
        sheet,
        count=1,
        flags=re.DOTALL,
    )
    if substitutions != 1:
        raise AssertionError("synthetic cell fixture was not found")
    items = "".join(f"<si><t>{value}</t></si>" for value in values)
    shared_strings = (
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"{items}</sst>"
    ).encode()
    return rewrite_zip(
        payload,
        {
            "xl/worksheets/sheet1.xml": sheet,
            "xl/sharedStrings.xml": shared_strings,
        },
    )


def set_encrypted_flag(payload: bytes) -> bytes:
    result = bytearray(payload)
    for signature, flag_offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        start = 0
        found = False
        while True:
            index = result.find(signature, start)
            if index < 0:
                break
            flags = struct.unpack_from("<H", result, index + flag_offset)[0]
            struct.pack_into("<H", result, index + flag_offset, flags | 0x1)
            start = index + len(signature)
            found = True
        if not found:
            raise AssertionError("ZIP header was not found")
    return bytes(result)


class XlsxParserTests(unittest.TestCase):
    def test_inspection_lists_sheets_without_choosing_one(self) -> None:
        sheets = inspect_xlsx_bytes(
            workbook_bytes(second_sheet=True),
            limits=limits(),
        )
        self.assertEqual([sheet.name for sheet in sheets], ["Синтетика", "Другая"])

    def test_explicit_sheet_is_required(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            parse_xlsx_bytes(workbook_bytes(), limits=limits(), sheet_name=None)
        self.assertEqual(caught.exception.code, "sheet_selection_required")

    def test_selected_sheet_is_read_incrementally_and_formula_is_unusable(self) -> None:
        rows = list(parse_xlsx_bytes(workbook_bytes(), limits=limits(), sheet_name="Синтетика"))
        self.assertTrue(all(isinstance(row, ReadOnlyRow) for row in rows))
        self.assertEqual(rows[0].cells[0], ReadOnlyCell("text", "sku"))
        self.assertEqual(rows[1].cells[0], ReadOnlyCell("text", "SYN-001"))
        self.assertEqual(rows[1].cells[1], ReadOnlyCell("number", 4))
        self.assertEqual(rows[2].cells[0], ReadOnlyCell("empty", None))
        self.assertEqual(rows[2].cells[1], ReadOnlyCell("formula", None))
        self.assertIsNone(rows[2].cells[1].value)

    def test_formula_cached_result_is_not_accepted(self) -> None:
        payload = workbook_bytes()
        parts = zip_parts(payload)
        sheet = parts["xl/worksheets/sheet1.xml"]
        sheet = sheet.replace(b"<v />", b"<v>999999</v>")
        payload = rewrite_zip(payload, {"xl/worksheets/sheet1.xml": sheet})
        self.assertIn(b"<v>999999</v>", zip_parts(payload)["xl/worksheets/sheet1.xml"])
        rows = list(parse_xlsx_bytes(payload, limits=limits(), sheet_name="Синтетика"))
        self.assertEqual(rows[2].cells[1].kind, "formula")
        self.assertIsNone(rows[2].cells[1].value)

    def test_hidden_sheet_cannot_be_selected(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            parse_xlsx_bytes(
                workbook_bytes(hidden=True),
                limits=limits(),
                sheet_name="Синтетика",
            )
        self.assertEqual(caught.exception.code, "hidden_sheet_not_selectable")

    def test_shared_string_count_limit_is_enforced(self) -> None:
        payload = shared_string_workbook(cell_index=0, values=("SYN-0", "SYN-1"))
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits(max_shared_strings=1))
        self.assertEqual(caught.exception.code, "shared_string_limit_exceeded")

    def test_out_of_range_shared_string_index_is_rejected_before_openpyxl(self) -> None:
        payload = shared_string_workbook(cell_index=1, values=("SYN-ONLY",))
        with patch("sima.xlsx_parser.load_workbook", side_effect=AssertionError("reader must not run")):
            with self.assertRaises(XlsxParseError) as caught:
                parse_xlsx_bytes(payload, limits=limits(), sheet_name="Синтетика")
        self.assertEqual(caught.exception.code, "shared_string_index_invalid")

    def test_missing_sheet_is_rejected(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            parse_xlsx_bytes(workbook_bytes(), limits=limits(), sheet_name="unknown")
        self.assertEqual(caught.exception.code, "sheet_not_found")

    def test_incorrect_worksheet_dimension_is_ignored(self) -> None:
        payload = workbook_bytes()
        sheet = zip_parts(payload)["xl/worksheets/sheet1.xml"]
        sheet = re.sub(rb'<dimension ref="[^"]+"', b'<dimension ref="A1"', sheet)
        payload = rewrite_zip(payload, {"xl/worksheets/sheet1.xml": sheet})
        rows = list(parse_xlsx_bytes(payload, limits=limits(), sheet_name="Синтетика"))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1].cells[0].value, "SYN-001")

    def test_bad_zip_is_rejected(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(b"not an xlsx archive", limits=limits())
        self.assertEqual(caught.exception.code, "archive_invalid")

    def test_corrupt_member_crc_is_rejected(self) -> None:
        payload = corrupt_member_data(workbook_bytes(), "xl/worksheets/sheet1.xml")
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits())
        self.assertEqual(caught.exception.code, "archive_integrity_failed")

    def test_archive_traversal_member_is_rejected(self) -> None:
        payload = rewrite_zip(workbook_bytes(), {}, {"../synthetic-escape.txt": b"no"})
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits())
        self.assertEqual(caught.exception.code, "archive_path_invalid")

    def test_encrypted_archive_is_rejected_before_reading_members(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(set_encrypted_flag(workbook_bytes()), limits=limits())
        self.assertEqual(caught.exception.code, "encrypted_archive_not_supported")

    def test_external_relationship_is_rejected(self) -> None:
        payload = workbook_bytes()
        rels = zip_parts(payload)["_rels/.rels"]
        addition = (
            b'<Relationship Id="rIdExternal" '
            b'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
            b'Target="https://example.invalid/" TargetMode="External"/>'
        )
        rels = rels.replace(b"</Relationships>", addition + b"</Relationships>")
        payload = rewrite_zip(payload, {"_rels/.rels": rels})
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits())
        self.assertEqual(caught.exception.code, "external_relationship_not_supported")

    def test_macro_and_embedded_content_are_rejected(self) -> None:
        for path in ("xl/vbaProject.bin", "xl/embeddings/object1.bin", "xl/activeX/control1.bin"):
            with self.subTest(path=path):
                with self.assertRaises(XlsxParseError) as caught:
                    inspect_xlsx_bytes(
                        rewrite_zip(workbook_bytes(), {}, {path: b"SYNTHETIC"}),
                        limits=limits(),
                    )
                self.assertEqual(caught.exception.code, "active_content_not_supported")

    def test_xml_dtd_and_entity_payload_is_rejected(self) -> None:
        payload = workbook_bytes()
        unsafe = (
            b'<!DOCTYPE worksheet [<!ENTITY x "SYNTHETIC">]>'
            b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            b'<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>&x;</t></is></c>'
            b'</row></sheetData></worksheet>'
        )
        payload = rewrite_zip(payload, {"xl/worksheets/sheet1.xml": unsafe})
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits())
        self.assertEqual(caught.exception.code, "xml_invalid_or_unsafe")

    def test_row_coordinates_are_checked_before_library_parse(self) -> None:
        payload = workbook_bytes()
        sheet = zip_parts(payload)["xl/worksheets/sheet1.xml"]
        sheet = sheet.replace(b'r="3"', b'r="100002"').replace(b'r="B3"', b'r="B100002"')
        payload = rewrite_zip(payload, {"xl/worksheets/sheet1.xml": sheet})
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits(max_rows=100_001))
        self.assertEqual(caught.exception.code, "row_limit_exceeded")

    def test_limits_cover_bytes_entries_expansion_ratio_and_cells(self) -> None:
        payload = workbook_bytes()
        cases = [
            ({"max_file_bytes": len(payload) - 1}, "file_size_limit_exceeded"),
            ({"max_archive_entries": 1}, "archive_entry_limit_exceeded"),
            ({"max_uncompressed_bytes": 32, "max_member_bytes": 32}, "archive_uncompressed_limit_exceeded"),
            ({"max_member_bytes": 32}, "archive_member_limit_exceeded"),
            ({"max_compression_ratio": 1}, "archive_ratio_limit_exceeded"),
            ({"max_rows": 2}, "row_limit_exceeded"),
            ({"max_columns": 1}, "column_limit_exceeded"),
            ({"max_cells_per_sheet": 1}, "sheet_cell_limit_exceeded"),
            ({"max_cell_characters": 4}, "cell_size_limit_exceeded"),
            ({"max_xml_depth": 2}, "xml_depth_limit_exceeded"),
        ]
        for overrides, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(XlsxParseError) as caught:
                    inspect_xlsx_bytes(payload, limits=limits(**overrides))
                self.assertEqual(caught.exception.code, expected)

    def test_sheet_count_limit_is_enforced(self) -> None:
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(workbook_bytes(second_sheet=True), limits=limits(max_sheets=1))
        self.assertEqual(caught.exception.code, "sheet_limit_exceeded")

    def test_duplicate_archive_part_is_rejected(self) -> None:
        output = BytesIO()
        with ZipFile(BytesIO(workbook_bytes()), "r") as source, ZipFile(
            output, "w", compression=ZIP_DEFLATED
        ) as target:
            for name in source.namelist():
                target.writestr(name, source.read(name))
            target.writestr("xl/workbook.xml", source.read("xl/workbook.xml"))
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(output.getvalue(), limits=limits())
        self.assertEqual(caught.exception.code, "archive_duplicate_part")

    def test_invalid_limit_configuration_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_rows_must_be_positive_integer"):
            limits(max_rows=0)
        with self.assertRaisesRegex(ValueError, "max_member_bytes_exceeds_total_uncompressed_limit"):
            limits(max_member_bytes=100, max_uncompressed_bytes=10)

    def test_synthetic_100k_row_streaming_measurement(self) -> None:
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet("benchmark")
        sheet.append(["synthetic_sku", "synthetic_quantity"])
        for index in range(1, 100_001):
            sheet.append([f"SYN-{index:06d}", index % 17])
        output = BytesIO()
        workbook.save(output)
        payload = output.getvalue()
        budget = limits(
            max_file_bytes=16 * 1024 * 1024,
            max_uncompressed_bytes=64 * 1024 * 1024,
            max_member_bytes=48 * 1024 * 1024,
            max_sheets=1,
            max_rows=100_001,
            max_columns=2,
            max_cells_per_sheet=200_002,
            max_cells_total=200_002,
            max_shared_strings=120_000,
            max_cell_characters=128,
        )

        tracemalloc.start()
        started = time.perf_counter()
        row_count = sum(
            1
            for _ in parse_xlsx_bytes(
                payload,
                limits=budget,
                sheet_name="benchmark",
            )
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            "CP012_XLSX_BENCHMARK "
            f"rows={row_count} archive_bytes={len(payload)} "
            f"elapsed_ms={elapsed_ms:.1f} peak_traced_bytes={peak_bytes}"
        )
        self.assertEqual(row_count, 100_001)
        # This is a synthetic CI regression budget, not a production file limit.
        self.assertLess(peak_bytes, 256 * 1024 * 1024)

    def test_header_validation_matches_csv_and_reports_shared_error_location(self) -> None:
        cases = [
            (("sku", ""), "header_missing", 2),
            (("SKU", "sku"), "header_duplicate", 2),
        ]
        for header, expected_code, expected_column in cases:
            with self.subTest(code=expected_code):
                with self.assertRaises(XlsxParseError) as caught:
                    list(
                        parse_xlsx_bytes(
                            workbook_bytes(header=header),
                            limits=limits(),
                            sheet_name="Синтетика",
                        )
                    )
                self.assertEqual(caught.exception.code, expected_code)
                self.assertEqual(caught.exception.row_number, 1)
                self.assertEqual(caught.exception.record_number, 1)
                self.assertEqual(caught.exception.column_number, expected_column)
                self.assertNotIn("sku", str(caught.exception).casefold())

    def test_invalid_row_error_uses_the_shared_error_contract(self) -> None:
        payload = workbook_bytes()
        sheet = zip_parts(payload)["xl/worksheets/sheet1.xml"]
        sheet = sheet.replace(b'r="3"', b'r="100002"').replace(b'r="B3"', b'r="B100002"')
        payload = rewrite_zip(payload, {"xl/worksheets/sheet1.xml": sheet})
        with self.assertRaises(XlsxParseError) as caught:
            inspect_xlsx_bytes(payload, limits=limits(max_rows=100_001))
        self.assertEqual(caught.exception.code, "row_limit_exceeded")
        self.assertEqual(caught.exception.row_number, 100002)
        self.assertEqual(caught.exception.record_number, 100002)
        self.assertIsNone(caught.exception.column_number)


if __name__ == "__main__":
    unittest.main()
