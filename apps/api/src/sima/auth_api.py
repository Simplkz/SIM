from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any, Callable
from urllib.parse import urlsplit
from uuid import UUID

import anyio
from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field


from sima.config import Settings
from sima.oidc import InvalidIdentityToken, JwksUnavailable, OIDCVerifier
from sima.oidc_browser import (
    install_browser_oidc_routes,
    load_oidc_metadata,
    provider_logout_url,
)
from sima.sessions import OIDCReplay, SessionNotFound, SessionStore, TenantNotFound


class IdentityTokenExchange(BaseModel):
    id_token: str = Field(min_length=32, max_length=16384)
    state: str = Field(min_length=32, max_length=256)


def _origin_tuple(value: str, *, strict_origin: bool) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    if (
        not hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.netloc.endswith(":")
        or (strict_origin and (parsed.path not in {"", "/"} or parsed.query or parsed.fragment))
    ):
        return None
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        return None
    effective_port = port if port is not None else (443 if scheme == "https" else 80)
    return scheme, hostname.lower(), effective_port


def _logout_request_is_same_origin(request: Request, settings: Settings) -> bool:
    if not settings.oidc_redirect_uri:
        return False
    expected = _origin_tuple(settings.oidc_redirect_uri, strict_origin=False)
    origin = request.headers.get("origin")
    if origin is not None:
        actual = _origin_tuple(origin, strict_origin=True)
    else:
        referer = request.headers.get("referer")
        actual = _origin_tuple(referer, strict_origin=False) if referer else None
    return expected is not None and actual == expected



def install_auth_routes(
    app: FastAPI,
    settings: Settings,
    verifier: OIDCVerifier | None,
    sessions: SessionStore | None,
    *,
    metadata_loader: Callable[[Settings], Any] = load_oidc_metadata,
    oauth_client_factory: Callable[..., Any] | None = None,
    verifier_factory: Callable[[Settings, dict[str, str]], Any] | None = None,
) -> None:
    @app.post("/v1/auth/challenge")
    def create_login_challenge(response: Response) -> dict[str, str]:
        if verifier is None or sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        challenge = sessions.create_challenge()
        response.set_cookie(
            key=settings.oidc_challenge_cookie_name,
            value=challenge.cookie_token,
            max_age=300,
            expires=300,
            path="/v1",
            secure=settings.environment not in {"development", "test"},
            httponly=True,
            samesite="lax",
        )
        response.headers["Cache-Control"] = "no-store"
        return {"state": challenge.state, "nonce": challenge.nonce}

    @app.post("/v1/auth/session")
    def exchange_identity_token(
        payload: IdentityTokenExchange,
        response: Response,
        request: Request,
    ) -> dict[str, bool]:
        if verifier is None or sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        try:
            principal = verifier.verify(payload.id_token)
        except JwksUnavailable:
            raise HTTPException(status_code=503, detail="identity_provider_unavailable") from None
        except InvalidIdentityToken:
            raise HTTPException(status_code=401, detail="invalid_identity_token") from None
        challenge_cookie = request.cookies.get(settings.oidc_challenge_cookie_name)
        try:
            issued = sessions.issue(payload.id_token, payload.state, challenge_cookie, principal)
        except OIDCReplay:
            raise HTTPException(status_code=401, detail="invalid_identity_token") from None
        max_age = max(
            0,
            int((issued.expires_at - datetime.now(timezone.utc)).total_seconds()),
        )
        response.set_cookie(
            key=settings.session_cookie_name,
            value=issued.token,
            max_age=max_age,
            expires=max_age,
            path="/v1",
            secure=settings.environment not in {"development", "test"},
            httponly=True,
            samesite="lax",
        )
        response.delete_cookie(
            key=settings.oidc_challenge_cookie_name,
            path="/v1",
            secure=settings.environment not in {"development", "test"},
            httponly=True,
            samesite="lax",
        )
        response.headers["Cache-Control"] = "no-store"
        return {"authenticated": True}

    @app.get("/v1/auth/session")
    def current_session(request: Request, response: Response) -> dict[str, object]:
        if sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        response.headers["Cache-Control"] = "no-store"
        try:
            return sessions.list_tenants(request.cookies.get(settings.session_cookie_name))
        except SessionNotFound:
            raise HTTPException(status_code=401, detail="authentication_required") from None

    @app.get("/v1/tenant-context")
    def selected_tenant_context(
        x_sima_tenant_id: Annotated[UUID, Header(alias="X-SIMA-Tenant-ID")],
        request: Request,
        response: Response,
    ) -> dict[str, str]:
        if sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        response.headers["Cache-Control"] = "no-store"
        try:
            return sessions.tenant_context(
                request.cookies.get(settings.session_cookie_name),
                str(x_sima_tenant_id),
            )
        except SessionNotFound:
            raise HTTPException(status_code=401, detail="authentication_required") from None
        except TenantNotFound:
            raise HTTPException(status_code=404, detail="tenant_not_found") from None

    @app.post("/v1/auth/logout", status_code=204)
    async def logout(request: Request, response: Response) -> Response:
        if settings.browser_oidc_enabled and not _logout_request_is_same_origin(request, settings):
            raise HTTPException(status_code=403, detail="logout_origin_invalid")
        revoke_failed = False
        if sessions is not None:
            try:
                await anyio.to_thread.run_sync(
                    sessions.revoke,
                    request.cookies.get(settings.session_cookie_name),
                )
            except Exception:
                # Always expire the browser cookie; report that server revocation was not confirmed.
                revoke_failed = True
        response.delete_cookie(
            key=settings.session_cookie_name,
            path="/v1",
            secure=settings.environment not in {"development", "test"},
            httponly=True,
            samesite="lax",
        )
        response.status_code = 204
        response.headers["Cache-Control"] = "no-store"
        if revoke_failed:
            response.status_code = 503
            return response
        logout_url = await provider_logout_url(settings, metadata_loader)
        if logout_url is not None:
            response.headers["X-SIMA-Logout-URL"] = logout_url
        return response

    install_browser_oidc_routes(
        app,
        settings,
        verifier,
        sessions,
        metadata_loader=metadata_loader,
        **({"oauth_client_factory": oauth_client_factory} if oauth_client_factory is not None else {}),
        **({"verifier_factory": verifier_factory} if verifier_factory is not None else {}),
    )
