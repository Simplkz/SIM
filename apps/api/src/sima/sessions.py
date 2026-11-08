from __future__ import annotations

import hashlib
import hmac
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator
from urllib.parse import urlsplit

import psycopg

from sima.config import Settings
from sima.oidc import OIDCPrincipal


class SessionNotFound(ValueError):
    """The app session is missing, expired, or revoked."""


class OIDCReplay(ValueError):
    """The same signed identity token or login challenge was already consumed."""


class TenantNotFound(ValueError):
    """The selected tenant is not available to this user."""


@dataclass(frozen=True, slots=True)
class LoginChallenge:
    state: str
    nonce: str
    cookie_token: str
    code_verifier: str


@dataclass(frozen=True, slots=True)
class IssuedSession:
    token: str
    expires_at: datetime
    user_id: str


@dataclass(frozen=True, slots=True)
class TenantContext:
    user_id: str
    tenant_id: str
    tenant_name: str


class SessionStore:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _connect(self) -> psycopg.Connection[Any]:
        url = self._settings.database_url
        if not url:
            raise RuntimeError("database is not configured")
        parsed = urlsplit(url)
        if parsed.scheme == "postgresql+psycopg":
            url = "postgresql://" + url.split("://", 1)[1]
        return psycopg.connect(url, connect_timeout=3)

    @staticmethod
    def _digest_ascii(value: str) -> bytes:
        try:
            raw = value.encode("ascii")
        except UnicodeEncodeError:
            return b""
        return hashlib.sha256(raw).digest()

    def _session_digest(self, value: str) -> bytes:
        try:
            raw = value.encode("ascii")
        except UnicodeEncodeError:
            return b""
        secret = self._settings.session_secret
        if secret is None:
            return hashlib.sha256(raw).digest()
        return hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).digest()

    def create_challenge(self) -> LoginChallenge:
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        cookie_token = secrets.token_urlsafe(32)
        code_verifier = secrets.token_urlsafe(64)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
        accepted = self._digest_ascii(cookie_token)
        state_hash = self._digest_ascii(state)
        nonce_hash = self._digest_ascii(nonce)
        with self._connect() as connection:
            created = connection.execute(
                "SELECT public.sima_create_oidc_challenge(%s, %s, %s, %s)",
                (accepted, state_hash, nonce_hash, expires_at),
            ).fetchone()[0]
        if not created:
            raise RuntimeError("could not create OIDC challenge")
        return LoginChallenge(state=state, nonce=nonce, cookie_token=cookie_token, code_verifier=code_verifier)

    def issue(
        self,
        id_token: str,
        state: str,
        challenge_cookie: str | None,
        principal: OIDCPrincipal,
    ) -> IssuedSession:
        challenge_hash = self._digest_ascii(challenge_cookie or "")
        state_hash = self._digest_ascii(state)
        nonce_hash = self._digest_ascii(principal.nonce)
        now = datetime.now(timezone.utc)
        expires_at = min(
            principal.expires_at,
            now + timedelta(seconds=self._settings.session_ttl_seconds),
        )
        if expires_at <= now:
            raise SessionNotFound("identity token is expired")
        token_hash = hashlib.sha256(id_token.encode("utf-8")).digest()
        session_token = secrets.token_urlsafe(32)
        session_hash = self._session_digest(session_token)
        with self._connect() as connection:
            accepted_challenge = connection.execute(
                "SELECT public.sima_consume_oidc_challenge(%s, %s, %s)",
                (challenge_hash, state_hash, nonce_hash),
            ).fetchone()[0]
            if not accepted_challenge:
                raise OIDCReplay("login challenge was invalid or already used")
            accepted_token = connection.execute(
                "SELECT public.sima_consume_oidc_token(%s, %s)",
                (token_hash, principal.expires_at),
            ).fetchone()[0]
            if not accepted_token:
                raise OIDCReplay("identity token was already exchanged")
            user_id = connection.execute(
                "SELECT public.sima_resolve_or_create_identity(%s, %s)",
                (principal.issuer, principal.subject),
            ).fetchone()[0]
            connection.execute(
                "SELECT public.sima_create_app_session(%s, %s, %s)",
                (user_id, session_hash, expires_at),
            )
        return IssuedSession(str(session_token), expires_at, str(user_id))

    def list_tenants(self, session_token: str | None) -> dict[str, Any]:
        digest = self._session_digest(session_token or "")
        with self._connect() as connection:
            row = connection.execute(
                "SELECT session.user_id FROM public.sima_resolve_app_session(%s) AS session",
                (digest,),
            ).fetchone()
            if row is None:
                raise SessionNotFound("session is unavailable")
            user_id = str(row[0])
            connection.execute("SELECT set_config('sima.user_id', %s, true)", (user_id,))
            tenants = connection.execute(
                """
                SELECT tenant.id, tenant.display_name
                FROM public.tenants AS tenant
                JOIN public.memberships AS membership
                  ON membership.tenant_id = tenant.id
                WHERE membership.user_id = %s
                ORDER BY tenant.display_name, tenant.id
                """,
                (user_id,),
            ).fetchall()
        return {
            "user": {"id": user_id},
            "tenants": [{"id": str(row[0]), "name": row[1]} for row in tenants],
        }

    @contextmanager
    def tenant_transaction(
        self,
        session_token: str | None,
        tenant_id: str,
    ) -> Iterator[tuple[psycopg.Connection[Any], TenantContext]]:
        """Bind verified identity and membership to one transaction and DB connection."""
        digest = self._digest_ascii(session_token or "")
        connection = self._connect()
        try:
            with connection.transaction():
                row = connection.execute(
                    "SELECT session.user_id FROM public.sima_resolve_app_session(%s) AS session",
                    (digest,),
                ).fetchone()
                if row is None:
                    raise SessionNotFound("session is unavailable")
                user_id = str(row[0])
                connection.execute("SELECT set_config('sima.user_id', %s, true)", (user_id,))
                tenant = connection.execute(
                    "SELECT id, display_name FROM public.tenants WHERE id = %s",
                    (tenant_id,),
                ).fetchone()
                if tenant is None:
                    raise TenantNotFound("tenant is unavailable")
                selected_tenant_id = str(tenant[0])
                connection.execute("SELECT set_config('sima.tenant_id', %s, true)", (selected_tenant_id,))
                yield connection, TenantContext(
                    user_id=user_id,
                    tenant_id=selected_tenant_id,
                    tenant_name=tenant[1],
                )
        finally:
            connection.close()

    def tenant_context(self, session_token: str | None, tenant_id: str) -> dict[str, str]:
        with self.tenant_transaction(session_token, tenant_id) as (_connection, context):
            return {
                "tenant_id": context.tenant_id,
                "name": context.tenant_name,
            }

    def revoke(self, session_token: str | None) -> None:
        if not session_token:
            return
        digest = self._digest_ascii(session_token)
        if not digest:
            return
        with self._connect() as connection:
            connection.execute("SELECT public.sima_revoke_app_session(%s)", (digest,))
