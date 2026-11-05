from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
import unittest
from typing import Any
from uuid import uuid4

import jwt
import psycopg
from cryptography.hazmat.primitives.asymmetric import rsa

from sima.config import Settings
from sima.main import create_app
from sima.oidc import OIDCVerifier
from sima.sessions import OIDCReplay, SessionStore, TenantNotFound
from test_oidc import StaticJwks, _b64url_integer


MIGRATOR_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()
APP_URL = os.environ.get("SIMA_TEST_APP_DATABASE_URL", "").strip()


async def asgi_request(
    path: str,
    *,
    method: str = "GET",
    headers: list[tuple[bytes, bytes]] | None = None,
    body: bytes = b"",
    target_app: Any,
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    first_receive = True

    async def receive() -> dict[str, Any]:
        nonlocal first_receive
        if first_receive:
            first_receive = False
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    request_headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if body:
        request_headers.append((b"content-type", b"application/json"))
    if headers:
        request_headers.extend(headers)
    scope: dict[str, Any] = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "root_path": "",
        "query_string": b"",
        "headers": request_headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    await target_app(scope, receive, send)
    return messages


def response_start(messages: list[dict[str, Any]]) -> dict[str, Any]:
    return next(item for item in messages if item["type"] == "http.response.start")


def response_body(messages: list[dict[str, Any]]) -> bytes:
    return b"".join(item.get("body", b"") for item in messages if item["type"] == "http.response.body")


@unittest.skipUnless(MIGRATOR_URL and APP_URL, "synthetic migrator and app database URLs are required")
class AuthSessionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.issuer = "https://issuer.synthetic.invalid"
        self.audience = "sima-api"
        self.subject = f"synthetic-subject-{uuid4()}"
        self.tenant_a, self.tenant_b = uuid4(), uuid4()
        self.user_a, self.user_b = uuid4(), uuid4()
        self.entity_a, self.entity_b = uuid4(), uuid4()
        self.challenge_hashes: list[bytes] = []
        self.token_hashes: list[bytes] = []
        self.addCleanup(self._cleanup)

        self.admin = psycopg.connect(MIGRATOR_URL)
        self.admin.execute(
            "INSERT INTO users (id) VALUES (%s), (%s)", (self.user_a, self.user_b)
        )
        self.admin.execute(
            "INSERT INTO auth_identities (user_id, issuer, subject) VALUES (%s, %s, %s)",
            (self.user_a, self.issuer, self.subject),
        )
        self.admin.execute(
            "INSERT INTO tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, "SIMA synthetic tenant A",
             self.tenant_b, "SIMA synthetic tenant B"),
        )
        self.admin.execute(
            "INSERT INTO legal_entities (id, tenant_id, display_name) VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.entity_a, self.tenant_a, "Synthetic entity A",
             self.entity_b, self.tenant_b, "Synthetic entity B"),
        )
        self.admin.execute(
            "INSERT INTO memberships (tenant_id, user_id) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, self.user_a, self.tenant_b, self.user_b),
        )
        self.admin.execute(
            "INSERT INTO membership_legal_entity_scopes "
            "(tenant_id, user_id, legal_entity_id) VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.tenant_a, self.user_a, self.entity_a,
             self.tenant_b, self.user_b, self.entity_b),
        )
        self.admin.commit()

        self.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = self.private_key.public_key().public_numbers()
        self.jwk = {
            "kty": "RSA", "use": "sig", "alg": "RS256", "kid": "synthetic-acceptance-key",
            "n": _b64url_integer(public.n), "e": _b64url_integer(public.e),
        }
        self.settings = Settings(
            environment="test",
            log_level="INFO",
            database_url=APP_URL,
            oidc_issuer=self.issuer,
            oidc_audience=self.audience,
            oidc_jwks_url=f"{self.issuer}/jwks",
        )
        self.sessions = SessionStore(self.settings)
        self.issue_errors: list[str] = []
        self.issue_diagnostics: list[dict[str, bool]] = []
        self.expected_state: str | None = None
        self.expected_nonce: str | None = None
        self.expected_challenge_hash: bytes | None = None
        original_issue = self.sessions.issue
        def record_issue_error(id_token, state, challenge_cookie, principal):
            self.issue_diagnostics.append({
                "state_matches": state == self.expected_state,
                "nonce_matches": principal.nonce == self.expected_nonce,
                "cookie_present": bool(challenge_cookie),
                "cookie_hash_matches": (
                    hashlib.sha256((challenge_cookie or "").encode("ascii")).digest()
                    == self.expected_challenge_hash
                ),
            })
            try:
                return original_issue(id_token, state, challenge_cookie, principal)
            except OIDCReplay as exc:
                self.issue_errors.append(str(exc))
                raise
        self.sessions.issue = record_issue_error
        self.app = create_app(
            self.settings,
            oidc_verifier=OIDCVerifier(self.settings, StaticJwks(self.jwk)),
            session_store=self.sessions,
        )

    def _cleanup(self) -> None:
        if not hasattr(self, "tenant_a"):
            return
        try:
            connection = psycopg.connect(MIGRATOR_URL)
            try:
                if self.challenge_hashes:
                    connection.execute(
                        "DELETE FROM oidc_login_challenges WHERE challenge_hash = ANY(%s)",
                        (self.challenge_hashes,),
                    )
                if self.token_hashes:
                    connection.execute(
                        "DELETE FROM oidc_token_exchanges WHERE token_hash = ANY(%s)",
                        (self.token_hashes,),
                    )
                connection.execute("DELETE FROM tenants WHERE id = ANY(%s)", ([self.tenant_a, self.tenant_b],))
                connection.execute("DELETE FROM users WHERE id = ANY(%s)", ([self.user_a, self.user_b],))
                connection.commit()
            finally:
                connection.close()
        except Exception:
            if hasattr(self, "admin"):
                self.admin.rollback()
                self.admin.close()
            raise
        if hasattr(self, "admin"):
            self.admin.close()

    def _token(self, nonce: str, *, subject: str | None = None) -> str:
        now = int(time.time())
        return jwt.encode(
            {"iss": self.issuer, "sub": subject or self.subject, "aud": self.audience,
             "iat": now, "exp": now + 300, "nonce": nonce},
            self.private_key,
            algorithm="RS256",
            headers={"kid": self.jwk["kid"]},
        )

    def _challenge(self) -> tuple[str, str, str]:
        messages = asyncio.run(asgi_request(
            "/v1/auth/challenge", method="POST", target_app=self.app,
        ))
        start = response_start(messages)
        self.assertEqual(start["status"], 200)
        response_headers = dict(start["headers"])
        self.assertEqual(response_headers[b"cache-control"], b"no-store")
        set_cookie = response_headers[b"set-cookie"].decode("ascii")
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=strict", set_cookie)
        cookie_pair = set_cookie.split(";", 1)[0]
        cookie_value = cookie_pair.split("=", 1)[1]
        self.challenge_hashes.append(hashlib.sha256(cookie_value.encode("ascii")).digest())
        body = json.loads(response_body(messages))
        return body["state"], body["nonce"], cookie_pair

    def _exchange(self, state: str, nonce: str, cookie: str, token: str) -> list[dict[str, Any]]:
        self.token_hashes.append(hashlib.sha256(token.encode("utf-8")).digest())
        return asyncio.run(asgi_request(
            "/v1/auth/session",
            method="POST",
            headers=[(b"cookie", cookie.encode("ascii"))],
            body=json.dumps({"id_token": token, "state": state}).encode("utf-8"),
            target_app=self.app,
        ))

    def test_challenge_token_session_tenant_rls_revocation_and_replay(self) -> None:
        state, nonce, challenge_cookie = self._challenge()
        cookie_value = challenge_cookie.split("=", 1)[1]
        challenge_hash = hashlib.sha256(cookie_value.encode("ascii")).digest()
        expected_state_hash = hashlib.sha256(state.encode("ascii")).digest()
        expected_nonce_hash = hashlib.sha256(nonce.encode("ascii")).digest()
        self.expected_state, self.expected_nonce = state, nonce
        self.expected_challenge_hash = challenge_hash
        row = self.admin.execute(
            "SELECT state_hash, nonce_hash, consumed_at FROM oidc_login_challenges WHERE challenge_hash = %s",
            (challenge_hash,),
        ).fetchone()
        self.assertEqual(row, (expected_state_hash, expected_nonce_hash, None))
        probe = self.admin.execute(
            "SELECT public.sima_consume_oidc_challenge(%s, %s, %s)",
            (challenge_hash, expected_state_hash, expected_nonce_hash),
        ).fetchone()[0]
        self.admin.rollback()
        self.assertTrue(probe)

        bad_nonce_token = self._token("wrong-synthetic-nonce")
        self.assertEqual(OIDCVerifier(self.settings, StaticJwks(self.jwk)).verify(bad_nonce_token).nonce,
                         "wrong-synthetic-nonce")
        bad_nonce = self._exchange(state, "wrong-synthetic-nonce", challenge_cookie, bad_nonce_token)
        self.assertEqual(response_start(bad_nonce)["status"], 401)
        row = self.admin.execute(
            "SELECT consumed_at FROM oidc_login_challenges WHERE challenge_hash = %s",
            (challenge_hash,),
        ).fetchone()
        self.assertEqual(row, (None,))

        accepted_token = self._token(nonce)
        self.assertEqual(OIDCVerifier(self.settings, StaticJwks(self.jwk)).verify(accepted_token).nonce, nonce)
        accepted = self._exchange(state, nonce, challenge_cookie, accepted_token)
        start = response_start(accepted)
        self.assertEqual(start["status"], 200, response_body(accepted).decode("utf-8") + repr(self.issue_errors) + repr(self.issue_diagnostics))
        response_headers = dict(start["headers"])
        self.assertEqual(response_headers[b"cache-control"], b"no-store")
        session_cookie = response_headers[b"set-cookie"].decode("ascii").split(";", 1)[0]
        self.assertTrue(session_cookie.startswith("sima_session="))
        session_token = session_cookie.split("=", 1)[1]
        self.assertEqual(json.loads(response_body(accepted)), {"authenticated": True})

        current = asyncio.run(asgi_request(
            "/v1/auth/session", headers=[(b"cookie", session_cookie.encode("ascii"))],
            target_app=self.app,
        ))
        self.assertEqual(response_start(current)["status"], 200)
        tenants = json.loads(response_body(current))["tenants"]
        self.assertEqual([row["id"] for row in tenants], [str(self.tenant_a)])

        selected = asyncio.run(asgi_request(
            "/v1/tenant-context",
            headers=[(b"cookie", session_cookie.encode("ascii")),
                     (b"x-sima-tenant-id", str(self.tenant_a).encode("ascii"))],
            target_app=self.app,
        ))
        self.assertEqual(response_start(selected)["status"], 200)
        self.assertEqual(json.loads(response_body(selected))["tenant_id"], str(self.tenant_a))
        denied = asyncio.run(asgi_request(
            "/v1/tenant-context",
            headers=[(b"cookie", session_cookie.encode("ascii")),
                     (b"x-sima-tenant-id", str(self.tenant_b).encode("ascii"))],
            target_app=self.app,
        ))
        self.assertEqual(response_start(denied)["status"], 404)
        self.assertEqual(json.loads(response_body(denied)), {"detail": "tenant_not_found"})

        with self.sessions.tenant_transaction(session_token, str(self.tenant_a)) as (connection, context):
            rows = connection.execute("SELECT id FROM legal_entities").fetchall()
            self.assertEqual(context.tenant_id, str(self.tenant_a))
            self.assertEqual([row[0] for row in rows], [self.entity_a])
        with self.assertRaises(TenantNotFound):
            with self.sessions.tenant_transaction(session_token, str(self.tenant_b)):
                self.fail("foreign tenant unexpectedly entered the transaction")

        replay_state, replay_nonce, replay_cookie = self._challenge()
        replay = self._exchange(replay_state, replay_nonce, replay_cookie, accepted_token)
        self.assertEqual(response_start(replay)["status"], 401)

        self.admin.execute(
            "DELETE FROM memberships WHERE tenant_id = %s AND user_id = %s",
            (self.tenant_a, self.user_a),
        )
        self.admin.commit()
        after_removal = asyncio.run(asgi_request(
            "/v1/auth/session", headers=[(b"cookie", session_cookie.encode("ascii"))],
            target_app=self.app,
        ))
        self.assertEqual(response_start(after_removal)["status"], 401)

        logged_out = asyncio.run(asgi_request(
            "/v1/auth/logout", method="POST",
            headers=[(b"cookie", session_cookie.encode("ascii"))], target_app=self.app,
        ))
        self.assertEqual(response_start(logged_out)["status"], 204)
        self.assertIn(b"Max-Age=0", dict(response_start(logged_out)["headers"])[b"set-cookie"])


if __name__ == "__main__":
    unittest.main()
