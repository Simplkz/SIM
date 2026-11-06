from __future__ import annotations

import unittest

from sima.csv_parser import CsvLimits, CsvParseError, parse_csv_bytes
from sima.tabular_contract import ReadOnlyCell, ReadOnlyRow


def limits(
    *,
    max_file_bytes: int = 1024,
    max_data_rows: int = 20,
    max_columns: int = 8,
    max_cell_characters: int = 64,
) -> CsvLimits:
    return CsvLimits(
        max_file_bytes=max_file_bytes,
        max_data_rows=max_data_rows,
        max_columns=max_columns,
        max_cell_characters=max_cell_characters,
    )


class CsvParserTests(unittest.TestCase):
    def test_unambiguous_delimiter_and_quoted_cells(self) -> None:
        table = parse_csv_bytes(
            b"name,quantity\n\"Tea, black\",5\n",
            limits=limits(),
        )
        self.assertEqual(table.delimiter, ",")
        self.assertEqual(table.headers, ("name", "quantity"))
        self.assertIsInstance(table.records[0], ReadOnlyRow)
        self.assertEqual(table.records[0].row_number, 2)
        self.assertEqual(
            table.records[0].cells,
            (ReadOnlyCell("text", "Tea, black"), ReadOnlyCell("text", "5")),
        )

    def test_utf8_bom_is_removed_from_first_header(self) -> None:
        table = parse_csv_bytes(
            "\ufeffname;quantity\nTea;5\n".encode("utf-8"),
            limits=limits(),
        )
        self.assertEqual(table.encoding, "utf-8-sig")
        self.assertEqual(table.headers[0], "name")

    def test_windows_1251_requires_explicit_choice(self) -> None:
        payload = "название;количество\nЧай;5\n".encode("cp1251")
        table = parse_csv_bytes(payload, limits=limits(), encoding="cp1251")
        self.assertEqual(
            tuple(cell.value for cell in table.records[0].cells),
            ("Чай", "5"),
        )
        self.assertTrue(all(cell.kind == "text" for cell in table.records[0].cells))
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(payload, limits=limits())
        self.assertEqual(caught.exception.code, "encoding_invalid")

    def test_formula_like_cell_remains_an_inert_string(self) -> None:
        table = parse_csv_bytes(
            b"name,value\nitem,=1+1\n",
            limits=limits(),
        )
        self.assertEqual(table.records[0].cells[1], ReadOnlyCell("text", "=1+1"))

    def test_multiple_possible_delimiters_fail_closed(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"a,b;c\n1,2;3\n", limits=limits())
        self.assertEqual(caught.exception.code, "delimiter_ambiguous")

    def test_explicit_delimiter_is_supported(self) -> None:
        table = parse_csv_bytes(
            b"name;quantity\nTea;5\n",
            limits=limits(),
            delimiter=";",
        )
        self.assertEqual(table.delimiter, ";")

    def test_unsupported_delimiter_is_rejected(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"a^b\n1^2\n", limits=limits(), delimiter="^")
        self.assertEqual(caught.exception.code, "delimiter_not_supported")

    def test_duplicate_headers_are_rejected_case_insensitively(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"Name,name\na,b\n", limits=limits(), delimiter=",")
        self.assertEqual(caught.exception.code, "header_duplicate")
        self.assertEqual(caught.exception.record_number, 1)
        self.assertEqual(caught.exception.column_number, 2)

    def test_blank_header_is_rejected(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"name,\na,b\n", limits=limits(), delimiter=",")
        self.assertEqual(caught.exception.code, "header_missing")

    def test_inconsistent_row_width_is_rejected(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"a,b\n1\n", limits=limits(), delimiter=",")
        self.assertEqual(caught.exception.code, "row_width_mismatch")
        self.assertEqual(caught.exception.record_number, 2)

    def test_file_size_limit_is_enforced(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(b"a,b\n1,2\n", limits=limits(max_file_bytes=4), delimiter=",")
        self.assertEqual(caught.exception.code, "file_size_limit_exceeded")

    def test_data_row_limit_is_enforced(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(
                b"a,b\n1,2\n3,4\n",
                limits=limits(max_data_rows=1),
                delimiter=",",
            )
        self.assertEqual(caught.exception.code, "row_limit_exceeded")
        self.assertEqual(caught.exception.record_number, 3)

    def test_column_limit_is_enforced(self) -> None:
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(
                b"a,b,c\n1,2,3\n",
                limits=limits(max_columns=2),
                delimiter=",",
            )
        self.assertEqual(caught.exception.code, "column_limit_exceeded")

    def test_cell_limit_is_enforced_without_echoing_value(self) -> None:
        secret_like = "SYNTHETIC_SENTINEL_TOO_LONG"
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(
                f"name\n{secret_like}\n".encode(),
                limits=limits(max_cell_characters=8),
                delimiter=",",
            )
        self.assertEqual(caught.exception.code, "cell_size_limit_exceeded")
        self.assertNotIn(secret_like, str(caught.exception))

    def test_empty_and_malformed_files_are_rejected(self) -> None:
        with self.assertRaises(CsvParseError) as empty:
            parse_csv_bytes(b"", limits=limits())
        self.assertEqual(empty.exception.code, "file_empty")
        with self.assertRaises(CsvParseError) as malformed:
            parse_csv_bytes(b"name\n\"unfinished\n", limits=limits(), delimiter=",")
        self.assertEqual(malformed.exception.code, "csv_malformed")

    def test_invalid_limits_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_data_rows_must_be_nonnegative_integer"):
            limits(max_data_rows=-1)
        with self.assertRaisesRegex(ValueError, "max_columns_must_be_positive_integer"):
            limits(max_columns=0)

    def test_empty_csv_fields_use_the_shared_empty_cell_type(self) -> None:
        table = parse_csv_bytes(b"name,quantity\nitem,\n", limits=limits())
        self.assertEqual(table.records[0].cells[1], ReadOnlyCell("empty", None))

    def test_malformed_row_error_uses_shared_location_without_echoing_data(self) -> None:
        marker = "SYNTHETIC_PRIVATE_SENTINEL"
        with self.assertRaises(CsvParseError) as caught:
            parse_csv_bytes(
                f"name,quantity\n{marker}\n".encode(),
                limits=limits(),
                delimiter=",",
            )
        self.assertEqual(caught.exception.code, "row_width_mismatch")
        self.assertEqual(caught.exception.row_number, 2)
        self.assertEqual(caught.exception.record_number, 2)
        self.assertIsNone(caught.exception.column_number)
        self.assertNotIn(marker, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
