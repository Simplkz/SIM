from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.parse import urlencode, urlsplit

import anyio
import httpx2
from authlib.integrations.httpx_client import AsyncOAuth2Client
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from sima.config import Settings
from sima.oidc import InvalidIdentityToken, JwksUnavailable, OIDCVerifier
from sima.sessions import OIDCReplay, SessionNotFound, SessionStore


class OIDCProviderUnavailable(RuntimeError):
    """Discovery or token endpoint failed closed without exposing provider content."""


def _origin(value: str) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(value)
        if parsed.username is not None or parsed.password is not None or not parsed.hostname:
            return None
        port = parsed.port
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in {"https", "http"}:
        return None
    return (scheme, parsed.hostname.lower(), port or (443 if scheme == "https" else 80))


def _validate_metadata(issuer: str, payload: object, *, allow_loopback_http: bool) -> dict[str, str]:
    if not isinstance(payload, dict) or payload.get("issuer") != issuer:
        raise OIDCProviderUnavailable("invalid discovery document")
    issuer_origin = _origin(issuer)
    if issuer_origin is None:
        raise OIDCProviderUnavailable("invalid issuer")
    if issuer_origin[0] != "https" and not (
        allow_loopback_http
        and issuer_origin[0] == "http"
        and issuer_origin[1] in {"localhost", "127.0.0.1", "::1"}
    ):
        raise OIDCProviderUnavailable("issuer transport is not secure")
    validated: dict[str, str] = {"issuer": issuer}
    for field in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
        endpoint = payload.get(field)
        if not isinstance(endpoint, str) or len(endpoint) > 2048:
            raise OIDCProviderUnavailable("required OIDC endpoint is missing")
        if _origin(endpoint) != issuer_origin:
            raise OIDCProviderUnavailable("OIDC endpoint origin does not match issuer")
        try:
            parsed = urlsplit(endpoint)
        except ValueError:
            raise OIDCProviderUnavailable("invalid OIDC endpoint") from None
        if parsed.query or parsed.fragment:
            raise OIDCProviderUnavailable("invalid OIDC endpoint")
        validated[field] = endpoint
    logout_endpoint = payload.get("end_session_endpoint")
    if logout_endpoint is not None:
        if (
            not isinstance(logout_endpoint, str)
            or len(logout_endpoint) > 2048
            or _origin(logout_endpoint) != issuer_origin
        ):
            raise OIDCProviderUnavailable("invalid logout endpoint")
        try:
            parsed = urlsplit(logout_endpoint)
        except ValueError:
            raise OIDCProviderUnavailable("invalid logout endpoint") from None
        if parsed.query or parsed.fragment:
            raise OIDCProviderUnavailable("invalid logout endpoint")
        validated["end_session_endpoint"] = logout_endpoint
    return validated


async def load_oidc_metadata(settings: Settings) -> dict[str, str]:
    issuer = settings.oidc_issuer
    if not issuer:
        raise OIDCProviderUnavailable("OIDC is not configured")
    discovery_uri = issuer.rstrip("/") + "/.well-known/openid-configuration"
    try:
        async with httpx2.AsyncClient(
            timeout=5.0,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            async with client.stream(
                "GET",
                discovery_uri,
                headers={"Accept": "application/json"},
            ) as response:
                content_length = response.headers.get("content-length")
                if content_length is not None and int(content_length) > 65536:
                    raise OIDCProviderUnavailable("discovery response exceeds limit")
                if response.status_code != 200:
                    raise OIDCProviderUnavailable("discovery request failed")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > 65536:
                        raise OIDCProviderUnavailable("discovery response exceeds limit")
                    body.extend(chunk)
            payload = json.loads(body)
    except OIDCProviderUnavailable:
        raise
    except Exception:
        raise OIDCProviderUnavailable("discovery request failed") from None
    return _validate_metadata(
        issuer,
        payload,
        allow_loopback_http=settings.environment in {"development", "test"},
    )


def _flow_key(secret: str) -> bytes:
    return hmac.new(
        secret.encode("utf-8"),
        b"SIM OIDC browser transaction v1",
        hashlib.sha256,
    ).digest()


def _seal_flow(settings: Settings, state: str, verifier: str) -> str:
    if not settings.session_secret:
        raise OIDCProviderUnavailable("flow encryption key is unavailable")
    nonce = secrets.token_bytes(12)
    plaintext = json.dumps(
        {"s": state, "v": verifier},
        separators=(",", ":"),
    ).encode("utf-8")
    encrypted = AESGCM(_flow_key(settings.session_secret)).encrypt(
        nonce,
        plaintext,
        b"sima-oidc-flow-v1",
    )
    return base64.urlsafe_b64encode(nonce + encrypted).rstrip(b"=").decode("ascii")


def _open_flow(settings: Settings, value: str | None) -> tuple[str, str] | None:
    if not settings.session_secret or not value or len(value) > 4096:
        return None
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        return None
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        if len(raw) < 12 + 16:
            return None
        plaintext = AESGCM(_flow_key(settings.session_secret)).decrypt(
            raw[:12],
            raw[12:],
            b"sima-oidc-flow-v1",
        )
        decoded = json.loads(plaintext)
        state, verifier = decoded["s"], decoded["v"]
        if (
            not isinstance(state, str)
            or not 32 <= len(state) <= 256
            or not isinstance(verifier, str)
            or not 43 <= len(verifier) <= 128
        ):
            return None
        return state, verifier
    except Exception:
        return None


def _secure_cookie(settings: Settings) -> bool:
    return settings.environment not in {"development", "test"}


def _flow_cookie_path(settings: Settings) -> str:
    # The browser sends these short-lived cookies to the externally registered callback.
    # Configuration validates this path against the supported exact callback allowlist.
    if settings.oidc_redirect_uri is None:
        return "/v1/auth/callback"
    return urlsplit(settings.oidc_redirect_uri).path or "/v1/auth/callback"


def _clear_flow(response: RedirectResponse, settings: Settings) -> None:
    response.delete_cookie(
        settings.oidc_flow_cookie_name,
        path=_flow_cookie_path(settings),
        secure=_secure_cookie(settings),
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        settings.oidc_challenge_cookie_name,
        path=_flow_cookie_path(settings),
        secure=_secure_cookie(settings),
        httponly=True,
        samesite="lax",
    )


def _browser_response(url: str, settings: Settings) -> RedirectResponse:
    response = RedirectResponse(url, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def provider_logout_url(
    settings: Settings,
    metadata_loader: Callable[[Settings], Any] = load_oidc_metadata,
) -> str | None:
    if not settings.browser_oidc_enabled:
        return None
    try:
        metadata = await metadata_loader(settings)
        endpoint = metadata.get("end_session_endpoint")
        if not endpoint or _origin(endpoint) != _origin(settings.oidc_issuer or ""):
            return None
        query = urlencode({
            "client_id": settings.oidc_client_id or "",
            "post_logout_redirect_uri": settings.oidc_post_logout_redirect_uri or "",
        })
        return endpoint + ("&" if "?" in endpoint else "?") + query
    except Exception:
        return None


def install_browser_oidc_routes(
    app: FastAPI,
    settings: Settings,
    verifier: OIDCVerifier | None,
    sessions: SessionStore | None,
    *,
    metadata_loader: Callable[[Settings], Any] = load_oidc_metadata,
    oauth_client_factory: Callable[..., Any] = AsyncOAuth2Client,
    verifier_factory: Callable[[Settings, dict[str, str]], Any] | None = None,
) -> None:
    verifier_cache: dict[str, Any] = {}
    verifier_lock = threading.Lock()

    async def metadata() -> dict[str, str]:
        if not settings.browser_oidc_enabled:
            raise OIDCProviderUnavailable("OIDC is not configured")
        return await metadata_loader(settings)

    def active_verifier(discovery: dict[str, str]) -> Any:
        if verifier is not None:
            return verifier
        if verifier_factory is not None:
            return verifier_factory(settings, discovery)
        uri = discovery["jwks_uri"]
        with verifier_lock:
            result = verifier_cache.get(uri)
            if result is None:
                configured = replace(
                    settings,
                    oidc_audience=settings.oidc_client_id,
                    oidc_jwks_url=uri,
                )
                result = OIDCVerifier(configured)
                verifier_cache[uri] = result
            return result

    def oauth_client() -> Any:
        return oauth_client_factory(
            settings.oidc_client_id,
            settings.oidc_client_secret,
            scope="openid",
            code_challenge_method="S256",
            timeout=5.0,
            follow_redirects=False,
            trust_env=False,
        )

    @app.get("/v1/auth/login", include_in_schema=False)
    async def start_login() -> RedirectResponse:
        if sessions is None or not settings.browser_oidc_enabled:
            raise HTTPException(status_code=503, detail="authentication_not_configured")
        try:
            discovery = await metadata()
            challenge = await anyio.to_thread.run_sync(sessions.create_challenge)
            code_verifier = secrets.token_urlsafe(48)
            client = oauth_client()
            try:
                authorization_url, returned_state = client.create_authorization_url(
                    discovery["authorization_endpoint"],
                    redirect_uri=settings.oidc_redirect_uri,
                    state=challenge.state,
                    nonce=challenge.nonce,
                    code_verifier=code_verifier,
                )
                if returned_state != challenge.state:
                    raise OIDCProviderUnavailable("authorization state mismatch")
                if _origin(authorization_url) != _origin(discovery["authorization_endpoint"]):
                    raise OIDCProviderUnavailable("authorization endpoint changed origin")
            finally:
                close = getattr(client, "aclose", None)
                if close is not None:
                    try:
                        await close()
                    except Exception:
                        pass
            response = _browser_response(authorization_url, settings)
            response.set_cookie(
                settings.oidc_flow_cookie_name,
                _seal_flow(settings, challenge.state, code_verifier),
                max_age=300,
                path=_flow_cookie_path(settings),
                secure=_secure_cookie(settings),
                httponly=True,
                samesite="lax",
            )
            response.set_cookie(
                settings.oidc_challenge_cookie_name,
                challenge.cookie_token,
                max_age=300,
                path=_flow_cookie_path(settings),
                secure=_secure_cookie(settings),
                httponly=True,
                samesite="lax",
            )
            return response
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=503, detail="identity_provider_unavailable") from None

    @app.get("/v1/auth/callback", include_in_schema=False)
    async def finish_login(request: Request) -> RedirectResponse:
        if sessions is None or not settings.browser_oidc_enabled:
            raise HTTPException(status_code=503, detail="authentication_not_configured")

        def failure() -> RedirectResponse:
            response = _browser_response("/?auth_error=login_failed", settings)
            _clear_flow(response, settings)
            return response

        code_values = request.query_params.getlist("code")
        state_values = request.query_params.getlist("state")
        if (
            len(code_values) != 1
            or len(state_values) != 1
            or not 1 <= len(code_values[0]) <= 2048
            or not 32 <= len(state_values[0]) <= 256
            or request.query_params.get("error") is not None
        ):
            return failure()
        state = state_values[0]
        flow = _open_flow(settings, request.cookies.get(settings.oidc_flow_cookie_name))
        challenge_cookie = request.cookies.get(settings.oidc_challenge_cookie_name)
        if flow is None or not challenge_cookie or not hmac.compare_digest(flow[0], state):
            return failure()
        code_verifier = flow[1]
        client = None
        try:
            discovery = await metadata()
            client = oauth_client()
            token_response = await client.fetch_token(
                discovery["token_endpoint"],
                code=code_values[0],
                redirect_uri=settings.oidc_redirect_uri,
                code_verifier=code_verifier,
            )
            raw_token = token_response.get("id_token") if isinstance(token_response, dict) else None
            if not isinstance(raw_token, str) or not 32 <= len(raw_token) <= 16384:
                return failure()
            selected_verifier = active_verifier(discovery)
            principal = await anyio.to_thread.run_sync(selected_verifier.verify, raw_token)
            issued = await anyio.to_thread.run_sync(
                sessions.issue,
                raw_token,
                state,
                challenge_cookie,
                principal,
            )
            max_age = max(
                0,
                int((issued.expires_at - datetime.now(timezone.utc)).total_seconds()),
            )
            response = _browser_response("/workspace", settings)
            response.set_cookie(
                settings.session_cookie_name,
                issued.token,
                max_age=max_age,
                path="/v1",
                secure=_secure_cookie(settings),
                httponly=True,
                samesite="lax",
            )
            _clear_flow(response, settings)
            return response
        except (InvalidIdentityToken, OIDCReplay, SessionNotFound, JwksUnavailable):
            return failure()
        except Exception:
            return failure()
        finally:
            if client is not None:
                close = getattr(client, "aclose", None)
                if close is not None:
                    try:
                        await close()
                    except Exception:
                        pass

