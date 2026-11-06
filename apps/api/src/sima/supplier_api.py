"""Read-only supplier API with tenant and legal-entity scope enforced in SQL."""

from __future__ import annotations

import sys
from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Query, Request

from sima.config import Settings
from sima.sessions import SessionNotFound, SessionStore, TenantContext, TenantNotFound


def _supplier_payload(row: tuple[object, ...]) -> dict[str, object]:
    return {
        "id": str(row[0]),
        "display_name": row[1],
        "legal_name": row[2],
        "registered_country_code": row[3],
        "archived": bool(row[4]),
        "revision": row[5],
        "created_at": row[6].isoformat(),
        "updated_at": row[7].isoformat(),
    }


def _offer_version_payload(row: tuple[object, ...]) -> dict[str, object]:
    def as_iso(value: object) -> str | None:
        return value.isoformat() if isinstance(value, (date, datetime)) else None

    return {
        "offer_id": str(row[0]),
        "product_id": str(row[1]),
        "revision": row[2],
        "price": {
            "amount": row[3],
            "currency_code": row[4],
            "basis": row[5],
            "base_unit_code": row[6],
            "package_id": str(row[7]) if row[7] is not None else None,
            "package_base_quantity": row[8],
        },
        "received_at": as_iso(row[9]),
        "valid_from": as_iso(row[10]),
        "valid_until": as_iso(row[11]),
        "lead_time": {"days": row[12], "day_type": row[13]},
        "incoterms": {
            "code": row[14],
            "edition": row[15],
            "named_place": row[16],
        },
        "payment_terms_source_text": row[17],
        "quantity_terms": row[18] or [],
    }


def _cursor_values(cursor: str | None) -> tuple[UUID | None, int | None]:
    if cursor is None or cursor == "":
        return None, None
    parts = cursor.split(":", 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="supplier_cursor_invalid")
    try:
        offer_id = UUID(parts[0])
        revision = int(parts[1])
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="supplier_cursor_invalid") from None
    if revision < 1:
        raise HTTPException(status_code=400, detail="supplier_cursor_invalid")
    return offer_id, revision


def _translate_session_error(error: Exception) -> None:
    if isinstance(error, SessionNotFound):
        raise HTTPException(status_code=401, detail="authentication_required") from None
    if isinstance(error, TenantNotFound):
        raise HTTPException(status_code=404, detail="tenant_not_available") from None
    raise error


def install_supplier_routes(
    app: FastAPI,
    settings: Settings,
    sessions: SessionStore | None,
) -> None:
    def require_sessions() -> SessionStore:
        if sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        return sessions

    def tenant_token(request: Request) -> str | None:
        return request.cookies.get(settings.session_cookie_name)

    def require_verified_tenant(
        active: SessionStore,
        request: Request,
        tenant_id: UUID,
    ) -> tuple[object, TenantContext]:
        manager = active.tenant_transaction(tenant_token(request), str(tenant_id))
        try:
            connection, context = manager.__enter__()
        except (SessionNotFound, TenantNotFound) as error:
            _translate_session_error(error)
        request.state.supplier_tenant_manager = manager
        return connection, context

    def close_verified_tenant(request: Request) -> None:
        manager = getattr(request.state, "supplier_tenant_manager", None)
        if manager is not None:
            manager.__exit__(*sys.exc_info())

    @app.get("/v1/suppliers")
    def list_suppliers(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        q: Annotated[str | None, Query(max_length=128)] = None,
        include_archived: bool = False,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ) -> dict[str, object]:
        active = require_sessions()
        connection, context = require_verified_tenant(active, request, x_sima_tenant_id)
        try:
            rows = connection.execute(
                """
                SELECT * FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)
                """,
                (None, q, include_archived, limit, offset),
            ).fetchall()
            return {
                "tenant_id": context.tenant_id,
                "suppliers": [_supplier_payload(row) for row in rows],
            }
        finally:
            close_verified_tenant(request)

    @app.get("/v1/suppliers/{supplier_id}")
    def get_supplier(
        supplier_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        include_archived: bool = False,
    ) -> dict[str, object]:
        active = require_sessions()
        connection, context = require_verified_tenant(active, request, x_sima_tenant_id)
        try:
            row = connection.execute(
                """
                SELECT * FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)
                """,
                (supplier_id, None, include_archived, 1, 0),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="supplier_not_found")
            return {
                "tenant_id": context.tenant_id,
                "supplier": _supplier_payload(row),
            }
        finally:
            close_verified_tenant(request)

    @app.get("/v1/suppliers/{supplier_id}/legal-entities/{legal_entity_id}/offer-versions")
    def list_supplier_offer_versions(
        supplier_id: UUID,
        legal_entity_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        after: Annotated[str | None, Query(max_length=64)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> dict[str, object]:
        active = require_sessions()
        after_offer_id, after_revision = _cursor_values(after)
        connection, context = require_verified_tenant(active, request, x_sima_tenant_id)
        try:
            rows = connection.execute(
                """
                SELECT * FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)
                """,
                (supplier_id, legal_entity_id, after_offer_id, after_revision, limit),
            ).fetchall()
            has_more = len(rows) > limit
            page = rows[:limit]
            versions = [_offer_version_payload(row) for row in page]
            next_cursor = (
                f"{versions[-1]['offer_id']}:{versions[-1]['revision']}"
                if has_more and versions else None
            )
            return {
                "tenant_id": context.tenant_id,
                "supplier_id": str(supplier_id),
                "legal_entity_id": str(legal_entity_id),
                "offer_versions": versions,
                "has_more": has_more,
                "next_cursor": next_cursor,
            }
        finally:
            close_verified_tenant(request)

    def deny_supplier_write(
        request: Request,
        x_sima_tenant_id: UUID,
    ) -> None:
        active = require_sessions()
        connection, _context = require_verified_tenant(active, request, x_sima_tenant_id)
        try:
            raise HTTPException(status_code=403, detail="supplier_write_not_authorized")
        finally:
            close_verified_tenant(request)

    @app.post("/v1/suppliers")
    def deny_supplier_create(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> None:
        deny_supplier_write(request, x_sima_tenant_id)

    @app.api_route("/v1/suppliers/{supplier_id}", methods=["PUT", "PATCH", "DELETE"])
    def deny_supplier_mutation(
        supplier_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> None:
        del supplier_id
        deny_supplier_write(request, x_sima_tenant_id)

    @app.api_route(
        "/v1/suppliers/{supplier_id}/legal-entities/{legal_entity_id}/offer-versions",
        methods=["POST", "PUT", "PATCH", "DELETE"],
    )
    def deny_supplier_offer_mutation(
        supplier_id: UUID,
        legal_entity_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> None:
        del supplier_id, legal_entity_id
        deny_supplier_write(request, x_sima_tenant_id)
