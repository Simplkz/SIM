from __future__ import annotations

import asyncio
import json
import unittest
from contextlib import contextmanager
from typing import Any

from sima.config import Settings
from sima.main import create_app
from sima.sessions import SessionNotFound, TenantContext, TenantNotFound


TENANT_A = "00000000-0000-4000-8000-000000000001"
TENANT_B = "00000000-0000-4000-8000-000000000002"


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

    def execute(self, query: str, parameters: object = None) -> _Cursor:
        self.statements.append((query, parameters))
        if "FROM public.legal_entities AS entity" in query:
            return _Cursor([("00000000-0000-4000-8000-000000000022", "Synthetic entity A")])
        if "FROM public.catalog_units" in query:
            return _Cursor([("EA", "count", "штука", "шт.")])
        if "FROM public.catalog_categories" in query:
            return _Cursor([("00000000-0000-4000-8000-000000000020", "Synthetic category", False, 1)])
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


class CatalogApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sessions = _Sessions()
        settings = Settings(environment="test", log_level="INFO", database_url=None)
        self.app = create_app(settings, session_store=self.sessions)

    def test_units_require_a_verified_session_and_tenant(self) -> None:
        missing_session = asyncio.run(_request(self.app, "/v1/catalog/units", cookie=None))
        unavailable_tenant = asyncio.run(
            _request(self.app, "/v1/catalog/units", tenant=TENANT_B)
        )
        allowed = asyncio.run(_request(self.app, "/v1/catalog/units"))
        self.assertEqual(_status(missing_session), 401)
        self.assertEqual(_status(unavailable_tenant), 404)
        self.assertEqual(_status(allowed), 200)
        self.assertEqual(_body(allowed)["units"][0]["code"], "EA")

    def test_legal_entity_read_requires_membership_and_applies_entity_scope(self) -> None:
        missing = asyncio.run(_request(self.app, "/v1/legal-entities", cookie=None))
        foreign = asyncio.run(_request(self.app, "/v1/legal-entities", tenant=TENANT_B))
        allowed = asyncio.run(_request(self.app, "/v1/legal-entities"))
        self.assertEqual(_status(missing), 401)
        self.assertEqual(_status(foreign), 404)
        self.assertEqual(_status(allowed), 200)
        self.assertEqual(_body(allowed), {
            "tenant_id": TENANT_A,
            "legal_entities": [{
                "id": "00000000-0000-4000-8000-000000000022",
                "name": "Synthetic entity A",
            }],
        })
        query, parameters = self.sessions.connection.statements[-1]
        self.assertIn("membership_legal_entity_scopes", query)
        self.assertIn("scope.user_id = %s", query)
        self.assertEqual(parameters, (TENANT_A, TENANT_A, "00000000-0000-4000-8000-000000000010"))

    def test_category_read_includes_current_revision(self) -> None:
        response = asyncio.run(_request(self.app, "/v1/catalog/categories"))
        self.assertEqual(_status(response), 200)
        self.assertEqual(
            _body(response)["categories"],
            [{
                "id": "00000000-0000-4000-8000-000000000020",
                "name": "Synthetic category",
                "archived": False,
                "revision": 1,
            }],
        )

    def test_product_read_uses_verified_header_tenant_not_query_input(self) -> None:
        response = asyncio.run(
            _request(
                self.app,
                f"/v1/catalog/products?tenant_id={TENANT_B}",
                tenant=TENANT_A,
            )
        )
        self.assertEqual(_status(response), 200)
        self.assertEqual(_body(response)["tenant_id"], TENANT_A)
        query, parameters = self.sessions.connection.statements[-1]
        self.assertIn("product.tenant_id = %s", query)
        self.assertIn(TENANT_A, parameters)

    def test_member_catalog_writes_fail_closed_without_an_approved_role_matrix(self) -> None:
        response = asyncio.run(
            _request(self.app, "/v1/catalog/products", method="POST")
        )
        self.assertEqual(_status(response), 403)
        self.assertEqual(_body(response)["detail"], "catalog_write_not_authorized")
        self.assertEqual(self.sessions.connection.statements, [])


if __name__ == "__main__":
    unittest.main()
