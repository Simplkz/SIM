"""Loopback-only, in-memory FastAPI harness for browser contract tests.

This module is guarded by a test-only opt-in. It must never be used as a hosted
or production API. It seeds only the checked-in synthetic M2 fixture in memory.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from sima.config import Settings
from sima.main import create_app
from sima.sessions import SessionNotFound, TenantContext, TenantNotFound

if os.environ.get("SIMA_LOOPBACK_API_E2E") != "true":
    raise RuntimeError("loopback API harness requires the explicit CI test opt-in")

TENANT_A = "00000000-0000-4000-8000-000000000001"
TENANT_B = "00000000-0000-4000-8000-000000000002"

_CONTEXTS = {
    "synthetic-session-a": TenantContext(
        user_id="00000000-0000-4000-8000-000000000010",
        tenant_id=TENANT_A,
        tenant_name="Synthetic Tenant Alpha",
    ),
    "synthetic-session-b": TenantContext(
        user_id="00000000-0000-4000-8000-000000000020",
        tenant_id=TENANT_B,
        tenant_name="Synthetic Tenant Beta",
    ),
}


class InMemorySyntheticSessions:
    """Fixed synthetic membership mapping; no OIDC, database, or external call."""

    @staticmethod
    def _context(session_token: str | None) -> TenantContext:
        context = _CONTEXTS.get(session_token or "")
        if context is None:
            raise SessionNotFound("synthetic session unavailable")
        return context

    def list_tenants(self, session_token: str | None) -> dict[str, object]:
        context = self._context(session_token)
        return {"tenants": [{"id": context.tenant_id, "name": context.tenant_name}]}

    def tenant_context(self, session_token: str | None, tenant_id: str) -> dict[str, str]:
        context = self._context(session_token)
        if context.tenant_id != tenant_id:
            raise TenantNotFound("synthetic tenant unavailable")
        return {"tenant_id": context.tenant_id, "name": context.tenant_name}

    @contextmanager
    def tenant_transaction(
        self,
        session_token: str | None,
        tenant_id: str,
    ) -> Iterator[tuple[None, TenantContext]]:
        context = self._context(session_token)
        if context.tenant_id != tenant_id:
            raise TenantNotFound("synthetic tenant unavailable")
        yield None, context


settings = Settings(
    environment="test",
    log_level="INFO",
    database_url=None,
    synthetic_m2_enabled=True,
)
app = create_app(settings, session_store=InMemorySyntheticSessions())
app.state.synthetic_integration_registry.engine_for(TENANT_A).run_full()
