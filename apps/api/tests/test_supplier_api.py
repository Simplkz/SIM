from __future__ import annotations

import asyncio
import json
import unittest
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import Any

from sima.config import Settings
from sima.main import create_app
from sima.sessions import SessionNotFound, TenantContext, TenantNotFound


TENANT_A = "00000000-0000-4000-8000-000000000001"
TENANT_B = "00000000-0000-4000-8000-000000000002"
SUPPLIER_A = "00000000-0000-4000-8000-000000000011"
ENTITY_A = "00000000-0000-4000-8000-000000000021"
OFFER_A = "00000000-0000-4000-8000-000000000031"
PRODUCT_A = "00000000-0000-4000-8000-000000000041"


class _Cursor:
    def __init__(self, rows: list[tuple[object, ...]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[object, ...]]:
        return self._rows

    def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None


class _Connection:
    def __init__(self) -> None:
        self.statements: list[tuple[str, object]] = []
        now = datetime(2026, 11, 6, 10, 0, tzinfo=timezone.utc)
        self.card = (
            SUPPLIER_A, "Synthetic supplier", "Synthetic supplier LLP",
            "KZ", False, 1, now, now,
        )
        self.offer_version = (
            OFFER_A, PRODUCT_A, 1, "1200.0000", "KZT", "package", "EA",
            "00000000-0000-4000-8000-000000000051", "12.000",
            now, date(2026, 11, 1), None, 5, "business",
            "FCA", 2020, "Synthetic origin", "Synthetic prepayment",
            [{"id": "00000000-0000-4000-8000-000000000061",
              "kind": "minimum_order", "quantity": "2.000",
              "basis": "package", "unit_code": "EA",
              "package_id": "00000000-0000-4000-8000-000000000051",
              "package_base_quantity": "12.000"}],
        )

    def execute(self, query: str, parameters: object = None) -> _Cursor:
        self.statements.append((query, parameters))
        if "sima_read_supplier_cards" in query:
            args = parameters
            supplier_id = str(args[0]) if args[0] is not None else None
            if supplier_id is not None and supplier_id != SUPPLIER_A:
                return _Cursor([])
            return _Cursor([self.card])
        if "sima_read_supplier_offer_versions" in query:
            supplier_id, entity_id = (str(value) for value in parameters[:2])
            if supplier_id != SUPPLIER_A or entity_id != ENTITY_A:
                return _Cursor([])
            return _Cursor([self.offer_version])
        return _Cursor([])


class _Sessions:
    def __init__(self) -> None:
        self.connection = _Connection()

    @contextmanager
    def tenant_transaction(self, session_token: str | None, tenant_id: str):
        if session_token != "synthetic-session":
            raise SessionNotFound("synthetic session is missing")
        if tenant_id != TENANT_A:
            raise TenantNotFound("synthetic tenant is not a member tenant")
        yield self.connection, TenantContext(
            user_id="00000000-0000-4000-8000-000000000010",
            tenant_id=tenant_id,
            tenant_name="Synthetic tenant A",
        )


async def _request(
    app: Any,
    path: str,
    *,
    method: str = "GET",
    tenant: str = TENANT_A,
    cookie: str | None = "sima_session=synthetic-session",
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []

    async def receive() -> dict[str, Any]:
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    request_path, _, query = path.partition("?")
    headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if tenant:
        headers.append((b"x-sima-tenant-id", tenant.encode("ascii")))
    if cookie:
        headers.append((b"cookie", cookie.encode("ascii")))
    await app(
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": request_path,
            "raw_path": request_path.encode("ascii"),
            "root_path": "",
            "query_string": query.encode("ascii"),
            "headers": headers,
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        },
        receive,
        send,
    )
    return messages


def _status(messages: list[dict[str, Any]]) -> int:
    return next(item["status"] for item in messages if item["type"] == "http.response.start")


def _body(messages: list[dict[str, Any]]) -> dict[str, Any]:
    payload = b"".join(
        item.get("body", b"") for item in messages if item["type"] == "http.response.body"
    )
    return json.loads(payload or b"{}")


class SupplierApiPermissionBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sessions = _Sessions()
        settings = Settings(environment="test", log_level="INFO", database_url=None)
        self.app = create_app(settings, session_store=self.sessions)

    def test_basic_supplier_card_is_tenant_scoped_and_excludes_identifiers(self) -> None:
        response = asyncio.run(_request(self.app, "/v1/suppliers"))
        self.assertEqual(_status(response), 200)
        body = _body(response)
        self.assertEqual(body["tenant_id"], TENANT_A)
        self.assertEqual(body["suppliers"][0]["id"], SUPPLIER_A)
        self.assertEqual(body["suppliers"][0]["legal_name"], "Synthetic supplier LLP")
        self.assertNotIn("identifiers", body["suppliers"][0])
        self.assertIn("sima_read_supplier_cards", self.sessions.connection.statements[-1][0])

    def test_supplier_detail_uses_same_404_for_unknown_or_foreign_id(self) -> None:
        missing = asyncio.run(
            _request(self.app, "/v1/suppliers/00000000-0000-4000-8000-000000000099")
        )
        self.assertEqual(_status(missing), 404)
        self.assertEqual(_body(missing)["detail"], "supplier_not_found")

    def test_offer_versions_require_entity_scope_and_preserve_source_values(self) -> None:
        path = f"/v1/suppliers/{SUPPLIER_A}/legal-entities/{ENTITY_A}/offer-versions"
        allowed = asyncio.run(_request(self.app, path))
        self.assertEqual(_status(allowed), 200)
        body = _body(allowed)
        self.assertEqual(body["offer_versions"][0]["price"]["amount"], "1200.0000")
        self.assertEqual(body["offer_versions"][0]["price"]["currency_code"], "KZT")
        self.assertEqual(body["offer_versions"][0]["price"]["package_base_quantity"], "12.000")
        self.assertEqual(body["offer_versions"][0]["valid_from"], "2026-11-01")
        self.assertEqual(body["offer_versions"][0]["quantity_terms"][0]["quantity"], "2.000")
        self.assertNotIn("external_sku", body["offer_versions"][0])

        unscoped = f"/v1/suppliers/{SUPPLIER_A}/legal-entities/{TENANT_B}/offer-versions"
        denied_data = asyncio.run(_request(self.app, unscoped))
        self.assertEqual(_status(denied_data), 200)
        self.assertEqual(_body(denied_data)["offer_versions"], [])

    def test_supplier_writes_and_identifier_routes_remain_closed(self) -> None:
        denied = asyncio.run(_request(self.app, "/v1/suppliers", method="POST"))
        self.assertEqual(_status(denied), 403)
        self.assertEqual(_body(denied)["detail"], "supplier_write_not_authorized")
        identifiers = asyncio.run(
            _request(self.app, f"/v1/suppliers/{SUPPLIER_A}/identifiers")
        )
        self.assertEqual(_status(identifiers), 404)

    def test_supplier_reads_fail_closed_for_missing_session_and_foreign_tenant(self) -> None:
        missing = asyncio.run(_request(self.app, "/v1/suppliers", cookie=None))
        foreign = asyncio.run(_request(self.app, "/v1/suppliers", tenant=TENANT_B))
        self.assertEqual(_status(missing), 401)
        self.assertEqual(_status(foreign), 404)


if __name__ == "__main__":
    unittest.main()
