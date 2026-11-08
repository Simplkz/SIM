from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from sima.config import Settings
from sima.oidc import InvalidIdentityToken, JwksUnavailable, OIDCVerifier
from sima.oidc_client import OIDCClient
from sima.sessions import OIDCReplay, SessionNotFound, SessionStore, TenantNotFound


logger = logging.getLogger(__name__)


class IdentityTokenExchange(BaseModel):
    id_token: str = Field(min_length=32, max_length=16384)
    state: str = Field(min_length=32, max_length=256)


def _oidc_active(settings: Settings, client: OIDCClient | None, sessions: SessionStore | None) -> bool:
    return bool(client and sessions and settings.oidc_redirect_uri and settings.oidc_post_logout_redirect_uri)


def _clear_login_cookies(response: Response, settings: Settings) -> None:
    secure = settings.environment in {"staging", "production"}
    for name in (settings.oidc_challenge_cookie_name, settings.oidc_pkce_cookie_name):
        response.delete_cookie(key=name, path="/v1", secure=secure, httponly=True, samesite="lax")


def _login_failure(settings: Settings) -> RedirectResponse:
    logger.info("auth.oidc.login.failed")
    callback = urlsplit(settings.oidc_redirect_uri or "")
    location = (f"{callback.scheme}://{callback.netloc}/?auth_error=login_failed"
                if callback.scheme and callback.netloc else "/?auth_error=login_failed")
    response = RedirectResponse(location, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    _clear_login_cookies(response, settings)
    return response


def _require_same_origin(request: Request, settings: Settings) -> None:
    origin = request.headers.get("origin")
    if origin is None:
        return
    callback = urlsplit(settings.oidc_redirect_uri or "")
    if origin != f"{callback.scheme}://{callback.netloc}":
        raise HTTPException(status_code=403, detail="cross_site_request")


def install_auth_routes(
    app: FastAPI,
    settings: Settings,
    verifier: OIDCVerifier | None,
    sessions: SessionStore | None,
    oidc_client: OIDCClient | None = None,
) -> None:
    @app.get("/v1/auth/login")
    def begin_oidc_login() -> Response:
        if verifier is None or not _oidc_active(settings, oidc_client, sessions):
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        assert oidc_client is not None and sessions is not None
        try:
            oidc_client.metadata()
            challenge = sessions.create_challenge()
            location = oidc_client.authorization_url(
                state=challenge.state,
                nonce=challenge.nonce,
                code_challenge=oidc_client.code_challenge(challenge.code_verifier),
            )
        except JwksUnavailable:
            raise HTTPException(status_code=503, detail="identity_provider_unavailable") from None
        secure = settings.environment in {"staging", "production"}
        response = RedirectResponse(location, status_code=302)
        for name, value in (
            (settings.oidc_challenge_cookie_name, challenge.cookie_token),
            (settings.oidc_pkce_cookie_name, challenge.code_verifier),
        ):
            response.set_cookie(key=name, value=value, max_age=300, expires=300, path="/v1",
                                secure=secure, httponly=True, samesite="lax")
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/v1/auth/callback")
    def finish_oidc_login(request: Request) -> Response:
        if verifier is None or not _oidc_active(settings, oidc_client, sessions):
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        code, state = request.query_params.get("code", ""), request.query_params.get("state", "")
        if request.query_params.get("error") or not code or not state or len(code) > 4096 or len(state) > 256:
            return _login_failure(settings)
        challenge_cookie = request.cookies.get(settings.oidc_challenge_cookie_name)
        code_verifier = request.cookies.get(settings.oidc_pkce_cookie_name)
        if not challenge_cookie or not code_verifier:
            return _login_failure(settings)
        assert oidc_client is not None and sessions is not None
        try:
            id_token = oidc_client.exchange_code(code, code_verifier)
            principal = verifier.verify(id_token)
            issued = sessions.issue(id_token, state, challenge_cookie, principal)
        except (JwksUnavailable, InvalidIdentityToken, OIDCReplay, SessionNotFound):
            return _login_failure(settings)
        logger.info("auth.oidc.login.succeeded")
        response = RedirectResponse("/workspace", status_code=303)
        secure = settings.environment in {"staging", "production"}
        max_age = max(0, int((issued.expires_at - datetime.now(timezone.utc)).total_seconds()))
        response.set_cookie(key=settings.session_cookie_name, value=issued.token, max_age=max_age,
                            expires=max_age, path="/v1", secure=secure, httponly=True,
                            samesite="strict")
        _clear_login_cookies(response, settings)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.post("/v1/auth/challenge")
    def create_login_challenge(response: Response, request: Request) -> dict[str, str]:
        _require_same_origin(request, settings)
        if verifier is None or sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        challenge = sessions.create_challenge()
        response.set_cookie(key=settings.oidc_challenge_cookie_name, value=challenge.cookie_token,
                            max_age=300, expires=300, path="/v1",
                            secure=settings.environment in {"staging", "production"},
                            httponly=True, samesite="strict")
        response.headers["Cache-Control"] = "no-store"
        return {"state": challenge.state, "nonce": challenge.nonce}

    @app.post("/v1/auth/session")
    def exchange_identity_token(payload: IdentityTokenExchange, response: Response, request: Request) -> dict[str, bool]:
        _require_same_origin(request, settings)
        if verifier is None or sessions is None:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        try:
            principal = verifier.verify(payload.id_token)
        except JwksUnavailable:
            raise HTTPException(status_code=503, detail="identity_provider_unavailable") from None
        except InvalidIdentityToken:
            raise HTTPException(status_code=401, detail="invalid_identity_token") from None
        try:
            issued = sessions.issue(payload.id_token, payload.state,
                                    request.cookies.get(settings.oidc_challenge_cookie_name), principal)
        except OIDCReplay:
            raise HTTPException(status_code=401, detail="invalid_identity_token") from None
        max_age = max(0, int((issued.expires_at - datetime.now(timezone.utc)).total_seconds()))
        secure = settings.environment in {"staging", "production"}
        response.set_cookie(key=settings.session_cookie_name, value=issued.token, max_age=max_age,
                            expires=max_age, path="/v1", secure=secure, httponly=True,
                            samesite="strict")
        response.delete_cookie(key=settings.oidc_challenge_cookie_name, path="/v1",
                               secure=secure, httponly=True, samesite="strict")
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
            return sessions.tenant_context(request.cookies.get(settings.session_cookie_name), str(x_sima_tenant_id))
        except SessionNotFound:
            raise HTTPException(status_code=401, detail="authentication_required") from None
        except TenantNotFound:
            raise HTTPException(status_code=404, detail="tenant_not_found") from None

    @app.post("/v1/auth/logout", status_code=204)
    def logout(request: Request, response: Response) -> Response:
        _require_same_origin(request, settings)
        if sessions is not None:
            sessions.revoke(request.cookies.get(settings.session_cookie_name))
        logger.info("auth.oidc.logout.completed")
        secure = settings.environment in {"staging", "production"}
        response.delete_cookie(key=settings.session_cookie_name, path="/v1",
                               secure=secure, httponly=True, samesite="strict")
        if oidc_client is not None:
            try:
                response.headers["X-SIMA-Logout-URL"] = oidc_client.logout_url()
            except JwksUnavailable:
                pass
        response.status_code = 204
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
