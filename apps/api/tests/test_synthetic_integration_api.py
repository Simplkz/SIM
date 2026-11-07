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


class _Sessions:
    @contextmanager
    def tenant_transaction(self, session_token: str | None, tenant_id: str):
        tenants = {"synthetic-session-a": TENANT_A, "synthetic-session-b": TENANT_B}
        if session_token not in tenants:
            raise SessionNotFound("synthetic session missing")
        if tenants[session_token] != tenant_id:
            raise TenantNotFound("synthetic tenant unavailable")
        user_id = (
            "00000000-0000-4000-8000-000000000010"
            if tenant_id == TENANT_A
            else "00000000-0000-4000-8000-000000000020"
        )
        yield object(), TenantContext(
            user_id=user_id,
            tenant_id=tenant_id,
            tenant_name=f"Synthetic tenant {tenant_id[-1]}",
        )


async def _request(
    app: Any,
    path: str,
    *,
    method: str = "GET",
    tenant: str = TENANT_A,
    cookie: str | None = "sima_session=synthetic-session-a",
    body: bytes = b"",
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    sent_request = False

    async def receive() -> dict[str, Any]:
        nonlocal sent_request
        if not sent_request:
            sent_request = True
            return {
                "type": "http.request",
                "body": body,
                "more_body": False,
            }
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    request_path, _, query = path.partition("?")
    headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if tenant:
        headers.append((b"x-sima-tenant-id", tenant.encode("ascii")))
    if cookie:
        headers.append((b"cookie", cookie.encode("ascii")))
    if body:
        headers.append((b"content-type", b"application/json"))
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


def _headers(messages: list[dict[str, Any]]) -> dict[bytes, bytes]:
    return dict(next(item["headers"] for item in messages if item["type"] == "http.response.start"))


def _body(messages: list[dict[str, Any]]) -> dict[str, Any]:
    payload = b"".join(
        item.get("body", b"") for item in messages if item["type"] == "http.response.body"
    )
    return json.loads(payload or b"{}")


class SyntheticIntegrationApiTests(unittest.TestCase):
    def setUp(self) -> None:
        settings = Settings(
            environment="test",
            log_level="INFO",
            database_url=None,
            synthetic_m2_enabled=True,
        )
        self.app = create_app(settings, session_store=_Sessions())

    def test_authenticated_tenant_can_sync_and_read_only_dashboard_returns_normalized_fixture(self) -> None:
        sync = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        dashboard = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard")
        )
        self.assertEqual(_status(sync), 200)
        self.assertEqual(_body(sync)["tenant_id"], TENANT_A)
        self.assertEqual(_body(sync)["run"]["status"], "success")
        self.assertEqual(_status(dashboard), 200)
        data = _body(dashboard)
        self.assertEqual(data["tenant_id"], TENANT_A)
        self.assertEqual(data["monitoring"]["record_versions"], 5)
        self.assertEqual(data["monitoring"]["source_freshness"], "unknown")
        self.assertEqual(data["source_profile"]["configuration_version"], "Unknown")
        self.assertEqual(_headers(dashboard)[b"cache-control"], b"no-store")

    def test_dashboard_requires_session_and_member_tenant(self) -> None:
        unauthenticated = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard", cookie=None)
        )
        foreign_tenant = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard", tenant=TENANT_B)
        )
        self.assertEqual(_status(unauthenticated), 401)
        self.assertEqual(_status(foreign_tenant), 404)

    def test_tenant_switch_does_not_expose_another_tenants_ephemeral_sync_state(self) -> None:
        synced = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        tenant_b = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/dashboard",
                tenant=TENANT_B,
                cookie="sima_session=synthetic-session-b",
            )
        )
        self.assertEqual(_status(synced), 200)
        self.assertEqual(_status(tenant_b), 200)
        self.assertEqual(_body(tenant_b)["tenant_id"], TENANT_B)
        self.assertEqual(_body(tenant_b)["monitoring"]["record_versions"], 0)

    def test_sync_rejects_payload_tenant_and_unknown_command_fields_without_echo(self) -> None:
        marker = b"private-synthetic-marker"
        response = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full","tenant_id":"' + marker + b'"}',
            )
        )
        body = b"".join(
            item.get("body", b"") for item in response if item["type"] == "http.response.body"
        )
        self.assertEqual(_status(response), 400)
        self.assertEqual(json.loads(body), {"detail": "sync_command_invalid"})
        self.assertNotIn(marker, body)

    def test_sync_rejects_unhashable_mode_without_internal_error(self) -> None:
        response = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":[]}',
            )
        )
        self.assertEqual(_status(response), 400)
        self.assertEqual(_body(response), {"detail": "sync_command_invalid"})

    def test_delta_before_full_returns_safe_failure_and_keeps_state_empty(self) -> None:
        delta = asyncio.run(
            _request(
                self.app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"delta"}',
            )
        )
        dashboard = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard")
        )
        self.assertEqual(_status(delta), 200)
        self.assertEqual(_body(delta)["run"]["error_code"], "full_sync_required")
        self.assertEqual(_body(dashboard)["monitoring"]["record_versions"], 0)

    def test_routes_are_absent_when_feature_flag_is_off(self) -> None:
        app = create_app(Settings(environment="test", log_level="INFO", database_url=None))
        response = asyncio.run(
            _request(app, "/v1/synthetic/integration/dashboard")
        )
        self.assertEqual(_status(response), 404)

    def test_enabled_routes_fail_closed_without_session_store(self) -> None:
        settings = Settings(
            environment="test",
            log_level="INFO",
            database_url=None,
            synthetic_m2_enabled=True,
        )
        app = create_app(settings)
        response = asyncio.run(
            _request(app, "/v1/synthetic/integration/dashboard")
        )
        self.assertEqual(_status(response), 503)
        self.assertEqual(_body(response), {"detail": "authentication_not_configured"})


if __name__ == "__main__":
    unittest.main()
