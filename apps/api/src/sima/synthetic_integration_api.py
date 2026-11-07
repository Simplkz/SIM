"""Opt-in synthetic-only API for local M2 integration exercises.

Routes are absent unless SIMA_ENABLE_SYNTHETIC_M2=true in development/test.
They require the existing authenticated tenant session and use an in-memory
simulator registry; no external source or database persistence is contacted.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Annotated, Iterator
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder

from sima.config import Settings
from sima.sessions import SessionNotFound, SessionStore, TenantNotFound
from sima.synthetic_integration import SyntheticIntegrationRegistry


def install_synthetic_integration_routes(
    app: FastAPI,
    settings: Settings,
    sessions: SessionStore | None,
) -> None:
    if (
        not settings.synthetic_m2_enabled
        or settings.environment not in {"development", "test"}
    ):
        return

    registry = SyntheticIntegrationRegistry()
    app.state.synthetic_integration_registry = registry

    def require_sessions() -> SessionStore:
        if sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        return sessions

    @contextmanager
    def verified_tenant(
        request: Request,
        tenant_id: UUID,
    ) -> Iterator[str]:
        active = require_sessions()
        try:
            with active.tenant_transaction(
                request.cookies.get(settings.session_cookie_name),
                str(tenant_id),
            ) as (_connection, context):
                yield context.tenant_id
        except SessionNotFound:
            raise HTTPException(status_code=401, detail="authentication_required") from None
        except TenantNotFound:
            raise HTTPException(status_code=404, detail="tenant_not_available") from None

    def no_store(response: Response) -> None:
        response.headers["Cache-Control"] = "no-store"

    @app.get("/v1/synthetic/integration/dashboard")
    def synthetic_dashboard(
        request: Request,
        response: Response,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> dict[str, object]:
        no_store(response)
        with verified_tenant(request, x_sima_tenant_id) as tenant_id:
            return registry.engine_for(tenant_id).dashboard()

    @app.post("/v1/synthetic/integration/sync")
    async def synthetic_sync(
        request: Request,
        response: Response,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> dict[str, object]:
        no_store(response)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 1024:
                raise HTTPException(status_code=413, detail="sync_command_too_large")
            body.extend(chunk)
        try:
            command = json.loads(bytes(body))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="sync_command_invalid") from None
        if (
            not isinstance(command, dict)
            or set(command) != {"mode"}
            or not isinstance(command.get("mode"), str)
            or command["mode"] not in {"full", "delta"}
        ):
            raise HTTPException(status_code=400, detail="sync_command_invalid")

        with verified_tenant(request, x_sima_tenant_id) as tenant_id:
            engine = registry.engine_for(tenant_id)
            result = engine.run_full() if command["mode"] == "full" else engine.run_delta()
            return {
                "tenant_id": tenant_id,
                "run": jsonable_encoder(result),
            }
