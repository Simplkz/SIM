"""Read-only tenant-scoped catalog API until an approved write-role matrix exists."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Query, Request

from sima.config import Settings
from sima.sessions import SessionNotFound, SessionStore, TenantNotFound


_PRODUCT_SELECT = """
    SELECT product.id, product.internal_code, product.name, product.description,
           product.category_id, category.name, product.base_unit_code,
           unit.label_ru, unit.symbol, product.gtin, product.is_archived,
           product.revision, product.created_at, product.updated_at
    FROM public.catalog_products AS product
    LEFT JOIN public.catalog_categories AS category
      ON category.tenant_id = product.tenant_id
     AND category.id = product.category_id
    JOIN public.catalog_units AS unit ON unit.code = product.base_unit_code
"""


def _product_payload(row: tuple[object, ...]) -> dict[str, object]:
    category_id, category_name = row[4], row[5]
    return {
        "id": str(row[0]),
        "internal_code": row[1],
        "name": row[2],
        "description": row[3],
        "category": (
            None if category_id is None else
            {"id": str(category_id), "name": category_name}
        ),
        "base_unit": {"code": row[6], "label": row[7], "symbol": row[8]},
        "gtin": row[9],
        "archived": bool(row[10]),
        "revision": row[11],
        "created_at": row[12].isoformat(),
        "updated_at": row[13].isoformat(),
    }


def install_catalog_routes(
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

    def translate_session_error(error: Exception) -> None:
        if isinstance(error, SessionNotFound):
            raise HTTPException(status_code=401, detail="authentication_required") from None
        if isinstance(error, TenantNotFound):
            raise HTTPException(status_code=404, detail="tenant_not_available") from None
        raise error

    @app.get("/v1/legal-entities")
    def list_scoped_legal_entities(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> dict[str, object]:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(x_sima_tenant_id)) as (connection, context):
                rows = connection.execute(
                    """
                    SELECT entity.id, entity.display_name
                    FROM public.legal_entities AS entity
                    JOIN public.membership_legal_entity_scopes AS scope
                      ON scope.tenant_id = entity.tenant_id
                     AND scope.legal_entity_id = entity.id
                    WHERE entity.tenant_id = %s
                      AND scope.tenant_id = %s
                      AND scope.user_id = %s
                    ORDER BY lower(entity.display_name), entity.id
                    """,
                    (context.tenant_id, context.tenant_id, context.user_id),
                ).fetchall()
                return {
                    "tenant_id": context.tenant_id,
                    "legal_entities": [
                        {"id": str(row[0]), "name": row[1]}
                        for row in rows
                    ],
                }
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)

    @app.get("/v1/catalog/units")
    def list_units(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> dict[str, object]:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(x_sima_tenant_id)) as (connection, context):
                rows = connection.execute(
                    "SELECT code, dimension, label_ru, symbol FROM public.catalog_units ORDER BY code"
                ).fetchall()
                return {
                    "tenant_id": context.tenant_id,
                    "units": [
                        {"code": row[0], "dimension": row[1], "label": row[2], "symbol": row[3]}
                        for row in rows
                    ],
                }
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)

    @app.get("/v1/catalog/categories")
    def list_categories(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        include_archived: bool = False,
    ) -> dict[str, object]:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(x_sima_tenant_id)) as (connection, context):
                rows = connection.execute(
                    """
                    SELECT id, name, is_archived, revision
                    FROM public.catalog_categories
                    WHERE tenant_id = %s AND (%s OR NOT is_archived)
                    ORDER BY lower(name), id
                    """,
                    (context.tenant_id, include_archived),
                ).fetchall()
                return {
                    "tenant_id": context.tenant_id,
                    "categories": [
                        {
                            "id": str(row[0]),
                            "name": row[1],
                            "archived": bool(row[2]),
                            "revision": row[3],
                        }
                        for row in rows
                    ],
                }
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)

    @app.get("/v1/catalog/products")
    def list_products(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        q: Annotated[str | None, Query(max_length=128)] = None,
        include_archived: bool = False,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> dict[str, object]:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(x_sima_tenant_id)) as (connection, context):
                clauses = ["product.tenant_id = %s", "(%s OR NOT product.is_archived)"]
                parameters: list[object] = [context.tenant_id, include_archived]
                if q:
                    clauses.append(
                        "(strpos(lower(product.name), lower(%s)) > 0 "
                        "OR strpos(lower(coalesce(product.internal_code, '')), lower(%s)) > 0 "
                        "OR strpos(coalesce(product.gtin, ''), %s) > 0)"
                    )
                    parameters.extend((q, q, q))
                parameters.append(limit)
                rows = connection.execute(
                    _PRODUCT_SELECT
                    + " WHERE " + " AND ".join(clauses)
                    + " ORDER BY lower(product.name), product.id LIMIT %s",
                    parameters,
                ).fetchall()
                return {
                    "tenant_id": context.tenant_id,
                    "products": [_product_payload(row) for row in rows],
                }
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)

    @app.get("/v1/catalog/products/{product_id}")
    def get_product(
        product_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        include_archived: bool = False,
    ) -> dict[str, object]:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(x_sima_tenant_id)) as (connection, context):
                row = connection.execute(
                    _PRODUCT_SELECT
                    + " WHERE product.tenant_id = %s AND product.id = %s "
                      "AND (%s OR NOT product.is_archived)",
                    (context.tenant_id, product_id, include_archived),
                ).fetchone()
                if row is None:
                    raise HTTPException(status_code=404, detail="catalog_product_not_found")
                packages = connection.execute(
                    """
                    SELECT id, name, base_quantity::text
                    FROM public.catalog_product_packages
                    WHERE tenant_id = %s AND product_id = %s
                    ORDER BY lower(name), id
                    """,
                    (context.tenant_id, product_id),
                ).fetchall()
                attributes = connection.execute(
                    """
                    SELECT definition.attribute_key, definition.name, definition.data_type,
                           value.text_value, value.decimal_value::text,
                           value.boolean_value, value.enum_value
                    FROM public.catalog_attribute_values AS value
                    JOIN public.catalog_attribute_definitions AS definition
                      ON definition.tenant_id = value.tenant_id
                     AND definition.id = value.definition_id
                    WHERE value.tenant_id = %s AND value.product_id = %s
                    ORDER BY definition.attribute_key
                    """,
                    (context.tenant_id, product_id),
                ).fetchall()
                item = _product_payload(row)
                item["packages"] = [
                    {"id": str(package[0]), "name": package[1], "base_quantity": package[2]}
                    for package in packages
                ]
                item["attributes"] = [
                    {
                        "key": attribute[0],
                        "name": attribute[1],
                        "type": attribute[2],
                        "value": next(value for value in attribute[3:] if value is not None),
                    }
                    for attribute in attributes
                ]
                return {"tenant_id": context.tenant_id, "product": item}
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)

    @app.post("/v1/catalog/products")
    def deny_product_create(
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> None:
        _deny_catalog_write(request, x_sima_tenant_id)

    @app.api_route(
        "/v1/catalog/products/{product_id}",
        methods=["PUT", "PATCH", "DELETE"],
    )
    def deny_product_mutation(
        product_id: UUID,
        request: Request,
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
    ) -> None:
        _deny_catalog_write(request, x_sima_tenant_id)

    def _deny_catalog_write(request: Request, tenant_id: UUID) -> None:
        active = require_sessions()
        try:
            with active.tenant_transaction(tenant_token(request), str(tenant_id)):
                raise HTTPException(status_code=403, detail="catalog_write_not_authorized")
        except (SessionNotFound, TenantNotFound) as error:
            translate_session_error(error)
