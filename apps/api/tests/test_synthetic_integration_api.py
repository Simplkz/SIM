from __future__ import annotations

import asyncio
import json

import psycopg
import unittest
from contextlib import contextmanager
from typing import Any

from sima.config import Settings
from sima.main import create_app
from sima.sessions import SessionNotFound, TenantContext, TenantNotFound
from sima.synthetic_integration import IntegrationError, SyntheticResponseSimulator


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
    capture_server_error: bool = False,
    fail_response_body: bool = False,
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
        if fail_response_body and message["type"] == "http.response.body":
            raise ConnectionError("synthetic response body delivery failed")
        messages.append(message)

    request_path, _, query = path.partition("?")
    headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if tenant:
        headers.append((b"x-sima-tenant-id", tenant.encode("ascii")))
    if cookie:
        headers.append((b"cookie", cookie.encode("ascii")))
    if body:
        headers.append((b"content-type", b"application/json"))
    try:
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
    except Exception as error:
        if not capture_server_error:
            raise
        messages.append({"type": "test.server_error", "class": type(error).__name__})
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

    def test_dashboard_keeps_same_run_and_source_ids_scoped_to_authenticated_tenant(self) -> None:
        def sync(tenant: str, cookie: str, mode: str) -> dict[str, Any]:
            response = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/sync",
                    method="POST",
                    tenant=tenant,
                    cookie=cookie,
                    body=json.dumps({"mode": mode}).encode("utf-8"),
                )
            )
            self.assertEqual(_status(response), 200)
            return _body(response)["run"]

        session_a = "sima_session=synthetic-session-a"
        session_b = "sima_session=synthetic-session-b"

        # Both engines use the same fixture/source IDs and start their local
        # run counters at 1. Interleave distinct diagnostic outcomes.
        run_a1 = sync(TENANT_A, session_a, "full")
        run_b1 = sync(TENANT_B, session_b, "delta")
        run_a2 = sync(TENANT_A, session_a, "delta")
        run_b2 = sync(TENANT_B, session_b, "full")

        self.assertEqual((run_a1["run_id"], run_b1["run_id"]), (
            "synthetic-run-000001",
            "synthetic-run-000001",
        ))
        self.assertEqual((run_a2["run_id"], run_b2["run_id"]), (
            "synthetic-run-000002",
            "synthetic-run-000002",
        ))
        self.assertEqual((run_a1["mode"], run_a1["status"]), ("full", "success"))
        self.assertEqual((run_a2["mode"], run_a2["status"]), ("delta", "success"))
        self.assertEqual((run_b1["mode"], run_b1["status"]), ("delta", "failed"))
        self.assertEqual(run_b1["error_code"], "full_sync_required")
        self.assertEqual((run_b2["mode"], run_b2["status"]), ("full", "success"))

        dashboard_a_response = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard", tenant=TENANT_A, cookie=session_a)
        )
        dashboard_b_response = asyncio.run(
            _request(self.app, "/v1/synthetic/integration/dashboard", tenant=TENANT_B, cookie=session_b)
        )
        self.assertEqual((_status(dashboard_a_response), _status(dashboard_b_response)), (200, 200))
        dashboard_a = _body(dashboard_a_response)
        dashboard_b = _body(dashboard_b_response)

        self.assertEqual(dashboard_a["tenant_id"], TENANT_A)
        self.assertEqual(dashboard_b["tenant_id"], TENANT_B)
        self.assertEqual(dashboard_a["monitoring"]["record_versions"], 6)
        self.assertEqual(dashboard_b["monitoring"]["record_versions"], 5)
        self.assertTrue(all(row["tenant_id"] == TENANT_A for row in dashboard_a["records"]))
        self.assertTrue(all(row["tenant_id"] == TENANT_B for row in dashboard_b["records"]))

        identities_a = {
            (row["object_type"], row["source_record_id"])
            for row in dashboard_a["records"]
        }
        identities_b = {
            (row["object_type"], row["source_record_id"])
            for row in dashboard_b["records"]
        }
        self.assertEqual(len(identities_a), 5)
        self.assertEqual(identities_a, identities_b)
        revisions_a = {
            row["source_revision"]
            for row in dashboard_a["records"]
            if row["object_type"] == "inventory_balance"
        }
        revisions_b = {
            row["source_revision"]
            for row in dashboard_b["records"]
            if row["object_type"] == "inventory_balance"
        }
        self.assertEqual(revisions_a, {"synthetic-balance-rev-1", "synthetic-balance-rev-2"})
        self.assertEqual(revisions_b, {"synthetic-balance-rev-1"})

        history_a = dashboard_a["monitoring"]["runs"]
        history_b = dashboard_b["monitoring"]["runs"]
        self.assertEqual([row["run_id"] for row in history_a], [run_a1["run_id"], run_a2["run_id"]])
        self.assertEqual([row["run_id"] for row in history_b], [run_b1["run_id"], run_b2["run_id"]])
        self.assertEqual(
            [(row["mode"], row["status"]) for row in history_a],
            [("full", "success"), ("delta", "success")],
        )
        self.assertEqual(
            [(row["mode"], row["status"]) for row in history_b],
            [("delta", "failed"), ("full", "success")],
        )
        self.assertEqual(history_b[0]["last_success_at"], None)
        self.assertEqual(history_b[1]["last_success_at"], dashboard_b["monitoring"]["last_success_at"])
        self.assertEqual(history_a[-1]["last_success_at"], dashboard_a["monitoring"]["last_success_at"])

    def test_session_tenant_mismatch_denies_dashboard_and_sync_without_mutation(self) -> None:
        session_a = "sima_session=synthetic-session-a"
        session_b = "sima_session=synthetic-session-b"

        def sync(tenant: str, cookie: str, mode: str) -> dict[str, Any]:
            response = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/sync",
                    method="POST",
                    tenant=tenant,
                    cookie=cookie,
                    body=json.dumps({"mode": mode}).encode("utf-8"),
                )
            )
            self.assertEqual(_status(response), 200)
            return _body(response)["run"]

        def dashboard(tenant: str, cookie: str) -> dict[str, Any]:
            response = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/dashboard",
                    tenant=tenant,
                    cookie=cookie,
                )
            )
            self.assertEqual(_status(response), 200)
            return _body(response)

        # Seed distinct in-memory histories while both tenants reuse fixture
        # source IDs and engine-local run IDs.
        self.assertEqual(sync(TENANT_A, session_a, "full")["status"], "success")
        self.assertEqual(sync(TENANT_A, session_a, "delta")["status"], "success")
        failed_b = sync(TENANT_B, session_b, "delta")
        self.assertEqual((failed_b["status"], failed_b["error_code"]), ("failed", "full_sync_required"))
        self.assertEqual(sync(TENANT_B, session_b, "full")["status"], "success")

        before_a = dashboard(TENANT_A, session_a)
        before_b = dashboard(TENANT_B, session_b)
        self.assertEqual(before_a["monitoring"]["record_versions"], 6)
        self.assertEqual(before_b["monitoring"]["record_versions"], 5)
        self.assertEqual(
            [row["run_id"] for row in before_a["monitoring"]["runs"]],
            ["synthetic-run-000001", "synthetic-run-000002"],
        )
        self.assertEqual(
            [row["run_id"] for row in before_b["monitoring"]["runs"]],
            ["synthetic-run-000001", "synthetic-run-000002"],
        )

        mismatches = (
            (session_a, TENANT_B, "delta"),
            (session_b, TENANT_A, "full"),
        )
        for cookie, foreign_tenant, sync_mode in mismatches:
            foreign_dashboard = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/dashboard",
                    tenant=foreign_tenant,
                    cookie=cookie,
                )
            )
            self.assertEqual(_status(foreign_dashboard), 404)
            self.assertEqual(_body(foreign_dashboard), {"detail": "tenant_not_available"})

            foreign_sync = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/sync",
                    method="POST",
                    tenant=foreign_tenant,
                    cookie=cookie,
                    body=json.dumps({"mode": sync_mode}).encode("utf-8"),
                )
            )
            self.assertEqual(_status(foreign_sync), 404)
            self.assertEqual(_body(foreign_sync), {"detail": "tenant_not_available"})

        after_a = dashboard(TENANT_A, session_a)
        after_b = dashboard(TENANT_B, session_b)
        self.assertEqual(after_a, before_a)
        self.assertEqual(after_b, before_b)

    def test_missing_unknown_and_unsuitable_sessions_do_not_access_or_mutate_registry(self) -> None:
        session_a = "sima_session=synthetic-session-a"
        session_b = "sima_session=synthetic-session-b"

        def sync(tenant: str, cookie: str, mode: str) -> dict[str, Any]:
            response = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/sync",
                    method="POST",
                    tenant=tenant,
                    cookie=cookie,
                    body=json.dumps({"mode": mode}).encode("utf-8"),
                )
            )
            self.assertEqual(_status(response), 200)
            return _body(response)["run"]

        def dashboard(tenant: str, cookie: str) -> dict[str, Any]:
            response = asyncio.run(
                _request(
                    self.app,
                    "/v1/synthetic/integration/dashboard",
                    tenant=tenant,
                    cookie=cookie,
                )
            )
            self.assertEqual(_status(response), 200)
            return _body(response)

        # Seed distinct engine states before guarding access: A has a successful
        # full+delta history; B has a failed delta followed by a successful full.
        self.assertEqual(sync(TENANT_A, session_a, "full")["status"], "success")
        self.assertEqual(sync(TENANT_A, session_a, "delta")["status"], "success")
        failed_b = sync(TENANT_B, session_b, "delta")
        self.assertEqual(
            (failed_b["status"], failed_b["error_code"]),
            ("failed", "full_sync_required"),
        )
        self.assertEqual(sync(TENANT_B, session_b, "full")["status"], "success")

        before = {
            TENANT_A: dashboard(TENANT_A, session_a),
            TENANT_B: dashboard(TENANT_B, session_b),
        }
        registry = self.app.state.synthetic_integration_registry
        engines_before = dict(registry._engines)
        identities_before = {tenant: id(engine) for tenant, engine in engines_before.items()}
        self.assertEqual(set(engines_before), {TENANT_A, TENANT_B})

        original_engine_for = registry.engine_for
        registry_accesses: list[str] = []

        def track_engine_access(tenant_id: str) -> Any:
            registry_accesses.append(tenant_id)
            return original_engine_for(tenant_id)

        registry.engine_for = track_engine_access

        def assert_rejected(
            *,
            path: str,
            method: str,
            tenant: str,
            cookie: str | None,
            expected_status: int,
            expected_detail: str,
        ) -> None:
            response = asyncio.run(
                _request(
                    self.app,
                    path,
                    method=method,
                    tenant=tenant,
                    cookie=cookie,
                    body=(b'{"mode":"delta"}' if method == "POST" else b""),
                )
            )
            self.assertEqual(_status(response), expected_status)
            self.assertEqual(_body(response), {"detail": expected_detail})

        try:
            for tenant in (TENANT_A, TENANT_B):
                for path, method in (
                    ("/v1/synthetic/integration/dashboard", "GET"),
                    ("/v1/synthetic/integration/sync", "POST"),
                ):
                    assert_rejected(
                        path=path,
                        method=method,
                        tenant=tenant,
                        cookie=None,
                        expected_status=401,
                        expected_detail="authentication_required",
                    )
                    assert_rejected(
                        path=path,
                        method=method,
                        tenant=tenant,
                        cookie="sima_session=synthetic-session-unknown",
                        expected_status=401,
                        expected_detail="authentication_required",
                    )

            for cookie, foreign_tenant in (
                (session_a, TENANT_B),
                (session_b, TENANT_A),
            ):
                for path, method in (
                    ("/v1/synthetic/integration/dashboard", "GET"),
                    ("/v1/synthetic/integration/sync", "POST"),
                ):
                    assert_rejected(
                        path=path,
                        method=method,
                        tenant=foreign_tenant,
                        cookie=cookie,
                        expected_status=404,
                        expected_detail="tenant_not_available",
                    )
        finally:
            registry.engine_for = original_engine_for

        # Authorization failures stop before even looking up a tenant engine;
        # both existing histories and the registry itself remain untouched.
        self.assertEqual(registry_accesses, [])
        self.assertEqual(set(registry._engines), set(engines_before))
        self.assertEqual(
            {tenant: id(engine) for tenant, engine in registry._engines.items()},
            identities_before,
        )
        after = {
            TENANT_A: dashboard(TENANT_A, session_a),
            TENANT_B: dashboard(TENANT_B, session_b),
        }
        self.assertEqual(after, before)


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

    def test_engine_acquisition_failure_after_session_exit_is_generic_and_uncached(self) -> None:
        class _TrackingSessions(_Sessions):
            def __init__(self) -> None:
                self.completed_transactions = 0

            @contextmanager
            def tenant_transaction(self, session_token: str | None, tenant_id: str):
                with super().tenant_transaction(session_token, tenant_id) as verified:
                    yield verified
                self.completed_transactions += 1

        sessions = _TrackingSessions()
        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=sessions,
        )
        registry = app.state.synthetic_integration_registry

        def fail_simulator_factory() -> SyntheticResponseSimulator:
            raise IntegrationError("synthetic_engine_unavailable")

        registry._simulator_factory = fail_simulator_factory
        requests = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        for path, method, body in requests:
            response = asyncio.run(
                _request(
                    app,
                    path,
                    method=method,
                    body=body,
                    capture_server_error=True,
                )
            )
            self.assertEqual(_status(response), 500)
            response_body = b"".join(
                item.get("body", b"")
                for item in response
                if item["type"] == "http.response.body"
            )
            self.assertEqual(response_body, b"Internal Server Error")
            self.assertNotIn(b"synthetic_engine_unavailable", response_body)
            self.assertEqual(
                [item["class"] for item in response if item["type"] == "test.server_error"],
                ["IntegrationError"],
            )

        self.assertEqual(sessions.completed_transactions, 2)
        self.assertEqual(registry._engines, {})


    def test_dashboard_engine_failure_preserves_existing_sync_diagnostics(self) -> None:
        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_Sessions(),
        )
        registry = app.state.synthetic_integration_registry
        failed_delta = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"delta"}',
            )
        )
        self.assertEqual(_status(failed_delta), 200)
        self.assertEqual(_body(failed_delta)["run"]["error_code"], "full_sync_required")
        baseline = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        self.assertEqual(_status(baseline), 200)
        engine = registry.engine_for(TENANT_A)
        state_before = engine.dashboard()
        original_dashboard = engine.dashboard

        def fail_dashboard() -> dict[str, Any]:
            raise IntegrationError("synthetic_dashboard_failure")

        engine.dashboard = fail_dashboard
        try:
            response = asyncio.run(
                _request(
                    app,
                    "/v1/synthetic/integration/dashboard",
                    capture_server_error=True,
                )
            )
        finally:
            engine.dashboard = original_dashboard

        self.assertEqual(_status(response), 500)
        response_body = b"".join(
            item.get("body", b"")
            for item in response
            if item["type"] == "http.response.body"
        )
        self.assertEqual(response_body, b"Internal Server Error")
        self.assertNotIn(b"synthetic_dashboard_failure", response_body)
        self.assertEqual(
            [item["class"] for item in response if item["type"] == "test.server_error"],
            ["IntegrationError"],
        )
        self.assertEqual(engine.dashboard(), state_before)
        self.assertEqual(len(state_before["monitoring"]["runs"]), 2)


    def test_sync_failures_before_and_after_staging_keep_http_diagnostics_atomic(self) -> None:
        class _TrackingSessions(_Sessions):
            def __init__(self) -> None:
                self.completed_transactions = 0

            @contextmanager
            def tenant_transaction(self, session_token: str | None, tenant_id: str):
                with super().tenant_transaction(session_token, tenant_id) as verified:
                    yield verified
                self.completed_transactions += 1

        sessions = _TrackingSessions()
        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=sessions,
        )
        registry = app.state.synthetic_integration_registry
        engine = registry.engine_for(TENANT_A)
        before_first_page = engine.dashboard()
        engine.simulator = SyntheticResponseSimulator.from_fixture(
            registry._fixture, transient_failures={("full", None): 3}
        )

        failed_before_start = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        self.assertEqual(_status(failed_before_start), 200)
        failed_before_run = _body(failed_before_start)["run"]
        self.assertEqual((failed_before_run["status"], failed_before_run["error_code"]),
                         ("failed", "simulator_unavailable"))
        self.assertEqual(failed_before_run["inserted_records"], 0)
        self.assertFalse(failed_before_run["checkpoint_advanced"])
        after_first_page_failure = engine.dashboard()
        self.assertEqual(after_first_page_failure["records"], before_first_page["records"])
        self.assertEqual(after_first_page_failure["sync_checkpoint"], before_first_page["sync_checkpoint"])
        self.assertEqual(after_first_page_failure["monitoring"]["last_success_at"], None)
        self.assertEqual(after_first_page_failure["monitoring"]["runs"][-1]["error_code"],
                         "simulator_unavailable")

        engine.simulator = SyntheticResponseSimulator.from_fixture(registry._fixture)
        successful_full = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        self.assertEqual(_status(successful_full), 200)
        self.assertEqual(_body(successful_full)["run"]["status"], "success")
        committed_before_delta = engine.dashboard()
        delta_second_cursor = registry._fixture["delta_pages"][0]["next_cursor"]
        self.assertIsInstance(delta_second_cursor, str)
        engine.simulator = SyntheticResponseSimulator.from_fixture(
            registry._fixture,
            transient_failures={("delta", delta_second_cursor): 3},
        )

        failed_after_staging = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"delta"}',
            )
        )
        self.assertEqual(_status(failed_after_staging), 200)
        failed_after_run = _body(failed_after_staging)["run"]
        self.assertEqual((failed_after_run["status"], failed_after_run["error_code"]),
                         ("failed", "simulator_unavailable"))
        self.assertGreater(failed_after_run["fetched_records"], 0)
        self.assertGreater(failed_after_run["normalized_records"], 0)
        self.assertEqual(failed_after_run["inserted_records"], 0)
        self.assertFalse(failed_after_run["checkpoint_advanced"])

        dashboard_response = asyncio.run(
            _request(app, "/v1/synthetic/integration/dashboard")
        )
        self.assertEqual(_status(dashboard_response), 200)
        after_staged_failure = _body(dashboard_response)
        self.assertEqual(after_staged_failure["records"], committed_before_delta["records"])
        self.assertEqual(after_staged_failure["sync_checkpoint"],
                         committed_before_delta["sync_checkpoint"])
        self.assertEqual(
            after_staged_failure["monitoring"]["last_success_at"],
            committed_before_delta["monitoring"]["last_success_at"],
        )
        history = after_staged_failure["monitoring"]["runs"]
        self.assertEqual([run["status"] for run in history], ["failed", "success", "failed"])
        self.assertEqual([run["error_code"] for run in history],
                         ["simulator_unavailable", None, "simulator_unavailable"])
        self.assertEqual(sessions.completed_transactions, 4)

    def test_transaction_exit_failure_prevents_dashboard_and_sync_engine_effects(self) -> None:
        class _ExitFailingSessions:
            @contextmanager
            def tenant_transaction(
                self,
                session_token: str | None,
                tenant_id: str,
            ):
                yield object(), TenantContext(
                    user_id="00000000-0000-4000-8000-000000000010",
                    tenant_id=tenant_id,
                    tenant_name="Synthetic tenant",
                )
                raise psycopg.OperationalError("synthetic transaction exit failure")

        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_ExitFailingSessions(),
        )
        registry = app.state.synthetic_integration_registry
        original_engine_for = registry.engine_for
        engine_accesses: list[str] = []

        def track_engine_access(tenant_id: str) -> Any:
            engine_accesses.append(tenant_id)
            return original_engine_for(tenant_id)

        registry.engine_for = track_engine_access
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        for path, method, body in endpoints:
            response = asyncio.run(
                _request(
                    app,
                    path,
                    method=method,
                    body=body,
                    capture_server_error=True,
                )
            )
            self.assertEqual(_status(response), 500)
            response_body = b"".join(
                item.get("body", b"")
                for item in response
                if item["type"] == "http.response.body"
            )
            self.assertEqual(response_body, b"Internal Server Error")
            self.assertNotIn(b"synthetic transaction exit failure", response_body)
            self.assertEqual(
                [
                    item["class"]
                    for item in response
                    if item["type"] == "test.server_error"
                ],
                ["OperationalError"],
            )

        state_summary = {
            tenant_id: {
                "record_versions": state["monitoring"]["record_versions"],
                "run_count": len(state["monitoring"]["runs"]),
                "checkpoint": state["sync_checkpoint"],
            }
            for tenant_id, engine in registry._engines.items()
            for state in (engine.dashboard(),)
        }
        self.assertEqual(
            {"engine_accesses": engine_accesses, "engine_states": state_summary},
            {"engine_accesses": [], "engine_states": {}},
        )

    def test_session_context_body_operational_error_fails_closed_without_engine_access(self) -> None:
        class _BodyFailingTenantContext:
            @property
            def tenant_id(self) -> str:
                raise psycopg.OperationalError("synthetic context body failure")

        class _BodyFailingSessions:
            @contextmanager
            def tenant_transaction(self, session_token: str | None, tenant_id: str):
                yield object(), _BodyFailingTenantContext()

        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_BodyFailingSessions(),
        )
        registry = app.state.synthetic_integration_registry
        original_engine_for = registry.engine_for
        engine_accesses: list[str] = []

        def track_engine_access(tenant_id: str) -> Any:
            engine_accesses.append(tenant_id)
            return original_engine_for(tenant_id)

        registry.engine_for = track_engine_access
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        for path, method, body in endpoints:
            response = asyncio.run(
                _request(
                    app,
                    path,
                    method=method,
                    body=body,
                    capture_server_error=True,
                )
            )
            self.assertEqual(_status(response), 500)
            response_body = b"".join(
                item.get("body", b"")
                for item in response
                if item["type"] == "http.response.body"
            )
            self.assertEqual(response_body, b"Internal Server Error")
            self.assertNotIn(b"synthetic context body failure", response_body)
            self.assertEqual(
                [
                    item["class"]
                    for item in response
                    if item["type"] == "test.server_error"
                ],
                ["OperationalError"],
            )

        self.assertEqual(engine_accesses, [])
        self.assertEqual(registry._engines, {})

    def test_session_store_operational_error_fails_closed_without_engine_access(self) -> None:
        class _UnavailableSessions:
            @contextmanager
            def tenant_transaction(
                self,
                session_token: str | None,
                tenant_id: str,
            ):
                if tenant_id:
                    raise psycopg.OperationalError("synthetic store unavailable")
                yield object(), TenantContext(
                    user_id="00000000-0000-4000-8000-000000000010",
                    tenant_id=tenant_id,
                    tenant_name="Synthetic tenant",
                )

        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_UnavailableSessions(),
        )
        registry = app.state.synthetic_integration_registry
        original_engine_for = registry.engine_for
        engine_accesses: list[str] = []

        def track_engine_access(tenant_id: str) -> Any:
            engine_accesses.append(tenant_id)
            return original_engine_for(tenant_id)

        registry.engine_for = track_engine_access
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        try:
            for path, method, body in endpoints:
                response = asyncio.run(
                    _request(
                        app,
                        path,
                        method=method,
                        body=body,
                        capture_server_error=True,
                    )
                )
                self.assertEqual(_status(response), 500)
                response_body = b"".join(
                    item.get("body", b"")
                    for item in response
                    if item["type"] == "http.response.body"
                )
                self.assertEqual(response_body, b"Internal Server Error")
                self.assertNotIn(b"synthetic store unavailable", response_body)
                self.assertEqual(
                    [
                        item["class"]
                        for item in response
                        if item["type"] == "test.server_error"
                    ],
                    ["OperationalError"],
                )
        finally:
            registry.engine_for = original_engine_for

        self.assertEqual(engine_accesses, [])
        self.assertEqual(registry._engines, {})

    def test_routes_are_absent_when_flag_is_off_in_every_environment(self) -> None:
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        for environment in ("development", "test", "staging", "production"):
            with self.subTest(environment=environment):
                app = create_app(
                    Settings(
                        environment=environment,
                        log_level="INFO",
                        database_url=None,
                        synthetic_m2_enabled=False,
                    )
                )
                for path, method, body in endpoints:
                    response = asyncio.run(
                        _request(app, path, method=method, body=body)
                    )
                    self.assertEqual(_status(response), 404)
                self.assertFalse(hasattr(app.state, "synthetic_integration_registry"))

    def test_forbidden_environments_keep_routes_absent_even_if_settings_bypass_validation(self) -> None:
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"full"}'),
        )
        for environment in ("staging", "production"):
            with self.subTest(environment=environment):
                # Direct Settings construction intentionally bypasses
                # from_environment validation to test the installer guard too.
                app = create_app(
                    Settings(
                        environment=environment,
                        log_level="INFO",
                        database_url=None,
                        synthetic_m2_enabled=True,
                    )
                )
                for path, method, body in endpoints:
                    response = asyncio.run(
                        _request(app, path, method=method, body=body)
                    )
                    self.assertEqual(_status(response), 404)
                self.assertFalse(hasattr(app.state, "synthetic_integration_registry"))

    def test_enabled_routes_without_session_store_fail_before_engine_access(self) -> None:
        endpoints = (
            ("/v1/synthetic/integration/dashboard", "GET", b""),
            ("/v1/synthetic/integration/sync", "POST", b'{"mode":"delta"}'),
        )
        for environment in ("development", "test"):
            with self.subTest(environment=environment):
                settings = Settings(
                    environment=environment,
                    log_level="INFO",
                    database_url=None,
                    synthetic_m2_enabled=True,
                )
                app = create_app(settings)
                registry = app.state.synthetic_integration_registry
                original_engine_for = registry.engine_for
                engine_accesses: list[str] = []

                def track_engine_access(tenant_id: str) -> Any:
                    engine_accesses.append(tenant_id)
                    return original_engine_for(tenant_id)

                registry.engine_for = track_engine_access
                try:
                    for path, method, body in endpoints:
                        response = asyncio.run(
                            _request(app, path, method=method, body=body)
                        )
                        self.assertEqual(_status(response), 503)
                        self.assertEqual(
                            _body(response),
                            {"detail": "authentication_not_configured"},
                        )
                finally:
                    registry.engine_for = original_engine_for

                self.assertEqual(engine_accesses, [])
                self.assertEqual(registry._engines, {})

    def test_full_retry_after_response_loss_preserves_committed_delta_cursor_and_records(self) -> None:
        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_Sessions(),
        )
        registry = app.state.synthetic_integration_registry

        def sync(mode: str, *, lose_response: bool = False) -> list[dict[str, Any]]:
            return asyncio.run(
                _request(
                    app,
                    "/v1/synthetic/integration/sync",
                    method="POST",
                    body=json.dumps({"mode": mode}).encode("utf-8"),
                    capture_server_error=lose_response,
                    fail_response_body=lose_response,
                )
            )

        self.assertEqual(_status(sync("full")), 200)
        self.assertEqual(_body(sync("delta"))["run"]["status"], "success")
        engine = registry.engine_for(TENANT_A)
        before = engine.dashboard()
        checkpoint_before = engine.checkpoint
        self.assertEqual(checkpoint_before.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(checkpoint_before.delta_cursor, "synthetic-delta-cursor-002")
        self.assertEqual(before["monitoring"]["record_versions"], 6)

        lost = sync("full", lose_response=True)
        self.assertEqual(_status(lost), 200)
        self.assertFalse(any(item["type"] == "http.response.body" for item in lost))
        self.assertEqual(
            [item["class"] for item in lost if item["type"] == "test.server_error"],
            ["ConnectionError"],
        )
        after_lost = engine.dashboard()
        self.assertEqual(after_lost["records"], before["records"])
        self.assertEqual(engine.checkpoint.full_snapshot_id, checkpoint_before.full_snapshot_id)
        self.assertEqual(engine.checkpoint.delta_cursor, checkpoint_before.delta_cursor)
        history_after_lost = after_lost["monitoring"]["runs"]
        self.assertEqual([run["status"] for run in history_after_lost], ["success", "success", "success"])
        self.assertEqual([run["mode"] for run in history_after_lost], ["full", "delta", "full"])
        self.assertEqual(history_after_lost[-1]["inserted_records"], 0)
        self.assertFalse(history_after_lost[-1]["checkpoint_advanced"])
        self.assertEqual(
            history_after_lost[-1]["last_success_at"],
            after_lost["monitoring"]["last_success_at"],
        )
        self.assertEqual(len({run["run_id"] for run in history_after_lost}), 3)

        retry = sync("full")
        self.assertEqual(_status(retry), 200)
        retry_run = _body(retry)["run"]
        self.assertEqual((retry_run["status"], retry_run["inserted_records"]), ("success", 0))
        self.assertFalse(retry_run["checkpoint_advanced"])
        after_retry = engine.dashboard()
        self.assertEqual(after_retry["records"], before["records"])
        self.assertEqual(engine.checkpoint.full_snapshot_id, checkpoint_before.full_snapshot_id)
        self.assertEqual(engine.checkpoint.delta_cursor, checkpoint_before.delta_cursor)
        history = after_retry["monitoring"]["runs"]
        self.assertEqual([run["status"] for run in history], ["success"] * 4)
        self.assertEqual(len({run["run_id"] for run in history}), 4)
        self.assertEqual([run["mode"] for run in history], ["full", "delta", "full", "full"])
        self.assertEqual(history[-1]["run_id"], retry_run["run_id"])
        self.assertEqual(history[-1]["inserted_records"], 0)
        self.assertFalse(history[-1]["checkpoint_advanced"])
        self.assertEqual(history[-1]["last_success_at"], after_retry["monitoring"]["last_success_at"])

    def test_delta_retry_after_response_loss_resumes_at_committed_cursor_without_duplicate_record(self) -> None:
        app = create_app(
            Settings(
                environment="test",
                log_level="INFO",
                database_url=None,
                synthetic_m2_enabled=True,
            ),
            session_store=_Sessions(),
        )
        registry = app.state.synthetic_integration_registry
        baseline = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"full"}',
            )
        )
        self.assertEqual(_status(baseline), 200)
        engine = registry.engine_for(TENANT_A)
        before_delta = engine.dashboard()
        checkpoint_before = engine.checkpoint
        self.assertEqual(checkpoint_before.delta_cursor, "synthetic-delta-cursor-001")

        lost = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"delta"}',
                capture_server_error=True,
                fail_response_body=True,
            )
        )
        self.assertEqual(_status(lost), 200)
        self.assertFalse(any(item["type"] == "http.response.body" for item in lost))
        self.assertEqual(
            [item["class"] for item in lost if item["type"] == "test.server_error"],
            ["ConnectionError"],
        )
        after_lost = engine.dashboard()
        self.assertEqual(after_lost["monitoring"]["record_versions"], 6)
        self.assertEqual(len(after_lost["records"]), len(before_delta["records"]) + 1)
        self.assertEqual(engine.checkpoint.full_snapshot_id, checkpoint_before.full_snapshot_id)
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-002")
        delta_versions = [
            row for row in after_lost["records"] if row["object_type"] == "inventory_balance"
        ]
        self.assertEqual({row["source_revision"] for row in delta_versions},
                         {"synthetic-balance-rev-1", "synthetic-balance-rev-2"})
        history_after_lost = after_lost["monitoring"]["runs"]
        self.assertEqual([run["status"] for run in history_after_lost], ["success", "success"])
        self.assertEqual([run["mode"] for run in history_after_lost], ["full", "delta"])
        self.assertEqual(history_after_lost[-1]["inserted_records"], 1)
        self.assertTrue(history_after_lost[-1]["checkpoint_advanced"])
        self.assertEqual(
            history_after_lost[-1]["last_success_at"],
            after_lost["monitoring"]["last_success_at"],
        )

        retry = asyncio.run(
            _request(
                app,
                "/v1/synthetic/integration/sync",
                method="POST",
                body=b'{"mode":"delta"}',
            )
        )
        self.assertEqual(_status(retry), 200)
        retry_run = _body(retry)["run"]
        self.assertEqual((retry_run["status"], retry_run["inserted_records"]), ("success", 0))
        self.assertFalse(retry_run["checkpoint_advanced"])
        after_retry = engine.dashboard()
        self.assertEqual(after_retry["records"], after_lost["records"])
        self.assertEqual(engine.checkpoint.full_snapshot_id, checkpoint_before.full_snapshot_id)
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-002")
        history = after_retry["monitoring"]["runs"]
        self.assertEqual([run["status"] for run in history], ["success"] * 3)
        self.assertEqual(len({run["run_id"] for run in history}), 3)
        self.assertEqual([run["mode"] for run in history], ["full", "delta", "delta"])
        self.assertEqual(history[-1]["fetched_records"], 0)
        self.assertEqual(history[-1]["inserted_records"], 0)
        self.assertFalse(history[-1]["checkpoint_advanced"])
        self.assertEqual(history[-1]["run_id"], retry_run["run_id"])
        self.assertEqual(after_retry["monitoring"]["last_success_at"], retry_run["observed_at"])



if __name__ == "__main__":
    unittest.main()
