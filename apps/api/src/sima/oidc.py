from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import jwt

from sima.config import Settings


class InvalidIdentityToken(ValueError):
    """The token is invalid for this SIMA OIDC client."""


class JwksUnavailable(RuntimeError):
    """The configured key endpoint could not be read safely."""


class JwksProvider(Protocol):
    def key_for(self, kid: str) -> dict[str, Any]: ...


@dataclass(frozen=True, slots=True)
class OIDCPrincipal:
    issuer: str
    subject: str
    nonce: str
    expires_at: datetime


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


class HTTPJwksProvider:
    def __init__(self, url: str, *, ttl_seconds: int = 300, timeout_seconds: float = 3.0) -> None:
        self._url = url
        self._ttl_seconds = ttl_seconds
        self._timeout_seconds = timeout_seconds
        self._lock = threading.Lock()
        self._keys: dict[str, dict[str, Any]] = {}
        self._fetched_at = 0.0

    def key_for(self, kid: str) -> dict[str, Any]:
        with self._lock:
            if not self._keys or time.monotonic() - self._fetched_at >= self._ttl_seconds:
                self._refresh()
            key = self._keys.get(kid)
            if key is None:
                self._refresh()
                key = self._keys.get(kid)
            if key is None:
                raise InvalidIdentityToken("unknown signing key")
            return key

    def _refresh(self) -> None:
        request = Request(self._url, headers={"Accept": "application/json"}, method="GET")
        try:
            opener = build_opener(_NoRedirectHandler)
            with opener.open(request, timeout=self._timeout_seconds) as response:
                raw = response.read(65537)
        except JwksUnavailable:
            raise
        except (OSError, TimeoutError, URLError, ValueError):
            raise JwksUnavailable("OIDC key endpoint unavailable") from None
        if len(raw) > 65536:
            raise JwksUnavailable("OIDC key set exceeds size limit")
        try:
            document = json.loads(raw)
            rows = document["keys"]
            if not isinstance(rows, list) or len(rows) > 100:
                raise ValueError
            keys = {
                row["kid"]: row
                for row in rows
                if isinstance(row, dict)
                and isinstance(row.get("kid"), str)
                and row.get("kty") == "RSA"
                and row.get("use", "sig") == "sig"
                and row.get("alg", "RS256") == "RS256"
            }
        except (ValueError, KeyError, TypeError):
            raise JwksUnavailable("OIDC key set is malformed") from None
        if not keys:
            raise JwksUnavailable("OIDC key set has no supported signing keys")
        self._keys = keys
        self._fetched_at = time.monotonic()


class OIDCVerifier:
    def __init__(self, settings: Settings, jwks_provider: JwksProvider | None = None) -> None:
        if not settings.oidc_issuer or not settings.oidc_audience or not settings.oidc_jwks_url:
            raise ValueError("OIDC verification settings are incomplete")
        self._issuer = settings.oidc_issuer
        self._audience = settings.oidc_audience
        self._jwks = jwks_provider or HTTPJwksProvider(settings.oidc_jwks_url)

    def verify(self, raw_token: str) -> OIDCPrincipal:
        if not isinstance(raw_token, str) or not 32 <= len(raw_token) <= 16384:
            raise InvalidIdentityToken("invalid token size")
        try:
            header = jwt.get_unverified_header(raw_token)
            if header.get("alg") != "RS256":
                raise InvalidIdentityToken("unsupported signing algorithm")
            kid = header.get("kid")
            if not isinstance(kid, str) or not kid or len(kid) > 256:
                raise InvalidIdentityToken("invalid signing key identifier")
            jwk = self._jwks.key_for(kid)
            if (
                jwk.get("kid") != kid
                or jwk.get("kty") != "RSA"
                or jwk.get("use", "sig") != "sig"
                or jwk.get("alg", "RS256") != "RS256"
            ):
                raise InvalidIdentityToken("unsupported signing key")
            key = jwt.PyJWK.from_dict(jwk, algorithm="RS256").key
            claims = jwt.decode(
                raw_token,
                key=key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["iss", "sub", "aud", "iat", "exp", "nonce"]},
                leeway=30,
            )
            audience = claims.get("aud")
            authorized_party = claims.get("azp")
            if (
                isinstance(audience, list)
                and len(audience) > 1
                and authorized_party != self._audience
            ):
                raise InvalidIdentityToken("invalid authorized party")
            if authorized_party is not None and authorized_party != self._audience:
                raise InvalidIdentityToken("invalid authorized party")
            subject = claims.get("sub")
            if not isinstance(subject, str) or not subject.strip() or len(subject) > 512:
                raise InvalidIdentityToken("invalid subject")
            nonce = claims.get("nonce")
            if not isinstance(nonce, str) or not nonce or len(nonce) > 512:
                raise InvalidIdentityToken("invalid nonce")
            expires = claims.get("exp")
            if not isinstance(expires, (int, float)):
                raise InvalidIdentityToken("invalid expiration")
            return OIDCPrincipal(
                issuer=self._issuer,
                subject=subject,
                nonce=nonce,
                expires_at=datetime.fromtimestamp(expires, tz=timezone.utc),
            )
        except JwksUnavailable:
            raise
        except InvalidIdentityToken:
            raise
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise InvalidIdentityToken("token validation failed") from None
