from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from sima.config import Settings
from sima.oidc import JwksUnavailable


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


class OIDCClient:
    """Server-side OIDC Authorization Code client with PKCE S256."""

    def __init__(self, settings: Settings) -> None:
        if not all((settings.oidc_issuer, settings.oidc_client_id,
                    settings.oidc_redirect_uri, settings.oidc_post_logout_redirect_uri)):
            raise ValueError("OIDC browser settings are incomplete")
        self._settings = settings
        self._lock = threading.Lock()
        self._metadata_cache: dict[str, str] | None = None
        self._metadata_cached_until = 0.0

    @staticmethod
    def code_challenge(verifier: str) -> str:
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

    @staticmethod
    def _read_json(url: str, *, body: bytes | None = None,
                   headers: dict[str, str] | None = None) -> dict[str, object]:
        request = Request(url, data=body, headers=headers or {"Accept": "application/json"},
                          method="POST" if body is not None else "GET")
        try:
            opener = build_opener(_NoRedirectHandler)
            with opener.open(request, timeout=5.0) as response:
                raw = response.read(65537)
        except (HTTPError, OSError, TimeoutError, URLError, ValueError):
            raise JwksUnavailable("identity provider unavailable") from None
        if len(raw) > 65536:
            raise JwksUnavailable("identity provider response exceeds size limit")
        try:
            parsed = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            raise JwksUnavailable("identity provider response is malformed") from None
        if not isinstance(parsed, dict):
            raise JwksUnavailable("identity provider response is malformed")
        return parsed

    @staticmethod
    def _origin(value: str) -> tuple[str, str, int]:
        try:
            parsed = urlsplit(value)
            port = parsed.port
        except ValueError:
            raise JwksUnavailable("identity provider endpoint is invalid") from None
        if not parsed.scheme or not parsed.hostname:
            raise JwksUnavailable("identity provider endpoint is invalid")
        default_port = 443 if parsed.scheme == "https" else 80
        return parsed.scheme.lower(), parsed.hostname.lower(), port or default_port

    def metadata(self) -> dict[str, str]:
        now = time.monotonic()
        with self._lock:
            if self._metadata_cache is not None and now < self._metadata_cached_until:
                return dict(self._metadata_cache)
            issuer = (self._settings.oidc_issuer or "").rstrip("/")
            issuer_origin = self._origin(issuer)
            discovery_url = self._settings.oidc_discovery_url or issuer + "/.well-known/openid-configuration"
            document = self._read_json(discovery_url)
            metadata_issuer = document.get("issuer")
            if not isinstance(metadata_issuer, str) or metadata_issuer.rstrip("/") != issuer:
                raise JwksUnavailable("identity provider metadata issuer mismatch")
            required = ("authorization_endpoint", "token_endpoint", "end_session_endpoint")
            values: dict[str, str] = {}
            for name in required:
                value = document.get(name)
                if not isinstance(value, str) or len(value) > 2048:
                    raise JwksUnavailable("identity provider metadata is incomplete")
                parsed = urlsplit(value)
                if (
                    parsed.scheme not in {"https", "http"}
                    or not parsed.netloc
                    or parsed.username
                    or parsed.password
                    or parsed.query
                    or parsed.fragment
                    or self._origin(value) != issuer_origin
                ):
                    raise JwksUnavailable("identity provider endpoint is invalid")
                values[name] = value
            self._metadata_cache = values
            self._metadata_cached_until = now + 300
            return dict(values)

    def authorization_url(self, *, state: str, nonce: str, code_challenge: str) -> str:
        endpoint = self.metadata()["authorization_endpoint"]
        query = urlencode({
            "client_id": self._settings.oidc_client_id or "",
            "redirect_uri": self._settings.oidc_redirect_uri or "",
            "response_type": "code",
            "scope": "openid",
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        })
        parsed = urlsplit(endpoint)
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, ""))

    def exchange_code(self, code: str, code_verifier: str) -> str:
        if not 1 <= len(code) <= 4096 or not 43 <= len(code_verifier) <= 128:
            raise JwksUnavailable("authorization response is invalid")
        endpoint = self._settings.oidc_token_endpoint or self.metadata()["token_endpoint"]
        payload = urlencode({
            "grant_type": "authorization_code",
            "client_id": self._settings.oidc_client_id or "",
            "code": code,
            "redirect_uri": self._settings.oidc_redirect_uri or "",
            "code_verifier": code_verifier,
        }).encode("ascii")
        headers = {"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"}
        if self._settings.oidc_client_secret:
            credentials = ((self._settings.oidc_client_id or "") + ":" +
                           self._settings.oidc_client_secret).encode("utf-8")
            headers["Authorization"] = "Basic " + base64.b64encode(credentials).decode("ascii")
        response = self._read_json(endpoint, body=payload, headers=headers)
        token = response.get("id_token")
        if not isinstance(token, str) or not 32 <= len(token) <= 16384:
            raise JwksUnavailable("identity provider token response is invalid")
        return token

    def logout_url(self) -> str:
        endpoint = self.metadata()["end_session_endpoint"]
        query = urlencode({
            "client_id": self._settings.oidc_client_id or "",
            "post_logout_redirect_uri": self._settings.oidc_post_logout_redirect_uri or "",
        })
        parsed = urlsplit(endpoint)
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, ""))
