from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from sima.config import Settings
from sima.oidc import InvalidIdentityToken, JwksUnavailable, OIDCVerifier
from sima.sessions import OIDCReplay, SessionNotFound, SessionStore, TenantNotFound


class IdentityTokenExchange(BaseModel):
    id_token: str = Field(min_length=32, max_length=16384)
    state: str = Field(min_length=32, max_length=256)


def install_auth_routes(
    app: FastAPI,
    settings: Settings,
    verifier: OIDCVerifier | None,
    sessions: SessionStore | None,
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
            secure=settings.environment != "development",
            httponly=True,
            samesite="strict",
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
            secure=settings.environment != "development",
            httponly=True,
            samesite="strict",
        )
        response.delete_cookie(
            key=settings.oidc_challenge_cookie_name,
            path="/v1",
            secure=settings.environment != "development",
            httponly=True,
            samesite="strict",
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
    def logout(request: Request, response: Response) -> Response:
        if sessions is not None:
            sessions.revoke(request.cookies.get(settings.session_cookie_name))
        response.delete_cookie(
            key=settings.session_cookie_name,
            path="/v1",
            secure=settings.environment != "development",
            httponly=True,
            samesite="strict",
        )
        response.status_code = 204
        response.headers["Cache-Control"] = "no-store"
        return response
