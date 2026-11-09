from __future__ import annotations

import asyncio
import base64
import hashlib
import unittest
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from authlib.integrations.httpx_client import AsyncOAuth2Client

from sima.config import Settings
from sima.main import create_app
from sima.oidc import OIDCPrincipal
from sima.oidc_browser import OIDCProviderUnavailable, _validate_metadata
from sima.sessions import IssuedSession, LoginChallenge, OIDCReplay


METADATA = {
    "issuer": "https://login.synthetic.invalid",
    "authorization_endpoint": "https://login.synthetic.invalid/oauth/v2/authorize",
    "token_endpoint": "https://login.synthetic.invalid/oauth/v2/token",
    "jwks_uri": "https://login.synthetic.invalid/oauth/v2/keys",
    "end_session_endpoint": "https://login.synthetic.invalid/oidc/v1/end_session",
}
RAW_ID_TOKEN = "synthetic.id.token-with-no-real-identity-000000000000"


async def asgi_request(
    app: Any,
    path: str,
    *,
    method: str = "GET",
    headers: list[tuple[bytes, bytes]] | None = None,
) -> dict[str, Any]:
    parsed = urlsplit(path)
    messages: list[dict[str, Any]] = []
    received = False

    async def receive() -> dict[str, Any]:
        nonlocal received
        if received:
            return {"type": "http.disconnect"}
        received = True
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": parsed.path,
        "raw_path": parsed.path.encode("ascii"),
        "query_string": parsed.query.encode("ascii"),
        "root_path": "",
        "headers": [(b"host", b"localhost:3000"), (b"accept", b"*/*"), *(headers or [])],
        "client": ("127.0.0.1", 51000),
        "server": ("127.0.0.1", 3000),
    }
    await app(scope, receive, send)
    start = next(message for message in messages if message["type"] == "http.response.start")
    body = b"".join(
        message.get("body", b"")
        for message in messages
        if message["type"] == "http.response.body"
    )
    return {
        "status": start["status"],
        "headers": start["headers"],
        "body": body,
    }


def response_headers(response: dict[str, Any]) -> dict[bytes, list[bytes]]:
    output: dict[bytes, list[bytes]] = {}
    for name, value in response["headers"]:
        output.setdefault(name.lower(), []).append(value)
    return output


def response_cookies(response: dict[str, Any]) -> dict[str, str]:
    found: dict[str, str] = {}
    for value in response_headers(response).get(b"set-cookie", []):
        parsed = SimpleCookie()
        parsed.load(value.decode("ascii"))
        found.update({key: morsel.value for key, morsel in parsed.items()})
    return found


class FakeSessions:
    def __init__(self) -> None:
        self.challenge = LoginChallenge(
            state="s" * 43,
            nonce="n" * 43,
            cookie_token="c" * 43,
        )
        self.create_calls = 0
        self.issue_calls = 0
        self.revoke_calls: list[str | None] = []
        self.fail_revoke = False
        self.consumed = False
        self.issued_token = "synthetic-app-session-token"

    def create_challenge(self) -> LoginChallenge:
        self.create_calls += 1
        return self.challenge

    def issue(
        self,
        id_token: str,
        state: str,
        challenge_cookie: str | None,
        principal: OIDCPrincipal,
    ) -> IssuedSession:
        self.issue_calls += 1
        if self.consumed:
            raise OIDCReplay("synthetic replay")
        if (
            state != self.challenge.state
            or challenge_cookie != self.challenge.cookie_token
            or principal.nonce != self.challenge.nonce
        ):
            raise OIDCReplay("synthetic challenge mismatch")
        self.consumed = True
        return IssuedSession(
            self.issued_token,
            datetime.now(timezone.utc) + timedelta(hours=1),
            "synthetic-user-id",
        )

    def revoke(self, token: str | None) -> None:
        self.revoke_calls.append(token)
        if self.fail_revoke:
            raise RuntimeError("synthetic database outage")


class FakeVerifier:
    def __init__(self) -> None:
        self.tokens: list[str] = []

    def verify(self, raw_token: str) -> OIDCPrincipal:
        self.tokens.append(raw_token)
        return OIDCPrincipal(
            issuer=METADATA["issuer"],
            subject="synthetic-zitadel-subject",
            nonce="n" * 43,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )


class FakeOAuthClient:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.args = args
        self.options = kwargs
        self.auth_params: dict[str, Any] | None = None
        self.fetch_args: dict[str, Any] | None = None
        self.closed = False

    def create_authorization_url(self, endpoint: str, **kwargs: Any) -> tuple[str, str]:
        self.auth_params = kwargs
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(kwargs["code_verifier"].encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        query = urlencode({
            "client_id": self.args[0],
            "redirect_uri": kwargs["redirect_uri"],
            "response_type": "code",
            "scope": "openid",
            "state": kwargs["state"],
            "nonce": kwargs["nonce"],
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        })
        return endpoint + "?" + query, kwargs["state"]

    async def fetch_token(self, endpoint: str, **kwargs: Any) -> dict[str, str]:
        self.fetch_args = {"endpoint": endpoint, **kwargs}
        return {
            "id_token": RAW_ID_TOKEN,
            "access_token": "synthetic-access-token-must-not-be-stored",
            "refresh_token": "synthetic-refresh-token-must-not-be-stored",
        }

    async def aclose(self) -> None:
        self.closed = True


def response_cookie_paths(response: dict[str, Any]) -> dict[str, str]:
    found: dict[str, str] = {}
    for value in response_headers(response).get(b"set-cookie", []):
        parsed = SimpleCookie()
        parsed.load(value.decode("ascii"))
        found.update({key: morsel["path"] for key, morsel in parsed.items()})
    return found


class BrowserOIDCTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings.from_environment({
            "SIMA_ENV": "test",
            "OIDC_ISSUER": METADATA["issuer"],
            "OIDC_CLIENT_ID": "synthetic-sim-client",
            "OIDC_REDIRECT_URI": "http://127.0.0.1:4173/api/auth/callback/zitadel",
            "OIDC_POST_LOGOUT_REDIRECT_URI": "http://127.0.0.1:4173/",
            "SESSION_SECRET": "synthetic-session-secret-is-long-enough-32",
        })
        self.sessions = FakeSessions()
        self.verifier = FakeVerifier()
        self.clients: list[FakeOAuthClient] = []

        async def metadata_loader(_settings: Settings) -> dict[str, str]:
            return dict(METADATA)

        def oauth_factory(*args: Any, **kwargs: Any) -> FakeOAuthClient:
            client = FakeOAuthClient(*args, **kwargs)
            self.clients.append(client)
            return client

        self.metadata_loader = metadata_loader
        self.oauth_factory = oauth_factory
        self.app = create_app(
            self.settings,
            oidc_verifier=self.verifier,  # type: ignore[arg-type]
            session_store=self.sessions,  # type: ignore[arg-type]
            oidc_metadata_loader=self.metadata_loader,
            oidc_oauth_client_factory=self.oauth_factory,
        )

    def call(
        self,
        path: str,
        *,
        method: str = "GET",
        headers: list[tuple[bytes, bytes]] | None = None,
    ) -> dict[str, Any]:
        return asyncio.run(asgi_request(self.app, path, method=method, headers=headers))

    @staticmethod
    def cookies_header(cookies: dict[str, str]) -> tuple[bytes, bytes]:
        return b"cookie", "; ".join(f"{key}={value}" for key, value in cookies.items()).encode("ascii")

    def test_login_builds_s256_request_and_stores_encrypted_http_only_lax_flow_cookie(self) -> None:
        response = self.call("/v1/auth/login")
        self.assertEqual(response["status"], 303)
        headers = response_headers(response)
        authorization = headers[b"location"][0].decode("ascii")
        query = parse_qs(urlsplit(authorization).query)
        self.assertEqual(query["client_id"], ["synthetic-sim-client"])
        self.assertEqual(query["redirect_uri"], [self.settings.oidc_redirect_uri])
        self.assertEqual(query["state"], ["s" * 43])
        self.assertEqual(query["nonce"], ["n" * 43])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        verifier = self.clients[0].auth_params["code_verifier"]
        expected = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        self.assertEqual(query["code_challenge"], [expected])
        self.assertNotIn(verifier, authorization)
        cookies = response_cookies(response)
        self.assertIn("sima_oidc_flow", cookies)
        self.assertNotIn("s" * 43, cookies["sima_oidc_flow"])
        set_cookie = "\n".join(
            value.decode("ascii") for value in headers[b"set-cookie"]
        )
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=lax", set_cookie)
        self.assertIn("Max-Age=300", set_cookie)
        self.assertEqual(
            response_cookie_paths(response),
            {
                "sima_oidc_flow": "/api/auth/callback/zitadel",
                "sima_oidc_challenge": "/api/auth/callback/zitadel",
            },
        )
        self.assertEqual(self.sessions.create_calls, 1)

    def test_callback_verifies_state_nonce_and_issues_only_opaque_sim_cookie(self) -> None:
        login = self.call("/v1/auth/login")
        cookies = response_cookies(login)
        callback = self.call(
            "/v1/auth/callback?code=synthetic-authorization-code&state=" + "s" * 43,
            headers=[self.cookies_header(cookies)],
        )
        self.assertEqual(callback["status"], 303)
        self.assertEqual(response_headers(callback)[b"location"], [b"/workspace"])
        self.assertEqual(self.sessions.issue_calls, 1)
        self.assertEqual(self.verifier.tokens, [RAW_ID_TOKEN])
        fetch_args = self.clients[-1].fetch_args
        self.assertEqual(fetch_args["endpoint"], METADATA["token_endpoint"])
        self.assertEqual(fetch_args["redirect_uri"], self.settings.oidc_redirect_uri)
        self.assertEqual(fetch_args["code"], "synthetic-authorization-code")
        self.assertEqual(fetch_args["code_verifier"], self.clients[0].auth_params["code_verifier"])
        cookies_after = response_cookies(callback)
        self.assertEqual(cookies_after["sima_session"], self.sessions.issued_token)
        self.assertEqual(
            response_cookie_paths(callback),
            {
                "sima_oidc_flow": "/api/auth/callback/zitadel",
                "sima_oidc_challenge": "/api/auth/callback/zitadel",
                "sima_session": "/v1",
            },
        )
        self.assertNotIn("synthetic-access-token", repr(cookies_after))
        self.assertNotIn("synthetic-refresh-token", repr(cookies_after))
        self.assertTrue(self.clients[-1].closed)

    def test_callback_rejects_changed_state_before_token_exchange(self) -> None:
        login = self.call("/v1/auth/login")
        cookies = response_cookies(login)
        response = self.call(
            "/v1/auth/callback?code=synthetic-code&state=" + "x" * 43,
            headers=[self.cookies_header(cookies)],
        )
        self.assertEqual(response["status"], 303)
        self.assertEqual(response_headers(response)[b"location"], [b"/?auth_error=login_failed"])
        self.assertEqual(len(self.clients), 1)
        self.assertEqual(self.sessions.issue_calls, 0)

    def test_callback_rejects_duplicate_state_and_provider_error_content(self) -> None:
        login = self.call("/v1/auth/login")
        cookies = response_cookies(login)
        response = self.call(
            "/v1/auth/callback?code=synthetic-code&state=" + "s" * 43 + "&state=" + "s" * 43,
            headers=[self.cookies_header(cookies)],
        )
        self.assertEqual(response_headers(response)[b"location"], [b"/?auth_error=login_failed"])
        self.assertEqual(self.sessions.issue_calls, 0)
        self.assertNotIn(b"error_description", response["body"])

    def test_replayed_callback_does_not_issue_a_second_session(self) -> None:
        login = self.call("/v1/auth/login")
        cookies = response_cookies(login)
        path = "/v1/auth/callback?code=synthetic-code&state=" + "s" * 43
        headers = [self.cookies_header(cookies)]
        first = self.call(path, headers=headers)
        second = self.call(path, headers=headers)
        self.assertEqual(first["status"], 303)
        self.assertEqual(second["status"], 303)
        self.assertEqual(self.sessions.issue_calls, 2)
        self.assertTrue(self.sessions.consumed)
        self.assertEqual(response_headers(second)[b"location"], [b"/?auth_error=login_failed"])

    def test_login_fails_closed_when_discovery_is_unavailable_without_leaking_error(self) -> None:
        async def broken_loader(_settings: Settings) -> dict[str, str]:
            raise RuntimeError("synthetic provider secret must not leak")

        self.app = create_app(
            self.settings,
            session_store=self.sessions,  # type: ignore[arg-type]
            oidc_metadata_loader=broken_loader,
            oidc_oauth_client_factory=self.oauth_factory,
        )
        response = self.call("/v1/auth/login")
        self.assertEqual(response["status"], 503)
        self.assertNotIn(b"synthetic provider secret", response["body"])
        self.assertEqual(self.sessions.create_calls, 0)

    def test_logout_revokes_local_session_and_returns_registered_provider_logout(self) -> None:
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[(b"cookie", b"sima_session=synthetic-current-session"), (b"origin", b"http://127.0.0.1:4173")],
        )
        self.assertEqual(response["status"], 204)
        self.assertEqual(self.sessions.revoke_calls, ["synthetic-current-session"])
        logout_url = response_headers(response)[b"x-sima-logout-url"][0].decode("ascii")
        self.assertIn(METADATA["end_session_endpoint"], logout_url)
        self.assertIn("client_id=synthetic-sim-client", logout_url)
        self.assertIn("post_logout_redirect_uri=http%3A%2F%2Flocalhost%3A3000%2F", logout_url)

    def test_logout_rejects_foreign_origin_before_revoking_session(self) -> None:
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[
                (b"cookie", b"sima_session=synthetic-current-session"),
                (b"origin", b"https://attacker.synthetic.invalid"),
            ],
        )
        self.assertEqual(response["status"], 403)
        self.assertIn(b"logout_origin_invalid", response["body"])
        self.assertEqual(self.sessions.revoke_calls, [])
        self.assertNotIn(b"set-cookie", response_headers(response))

    def test_logout_rejects_missing_origin_and_referer_before_revoking_session(self) -> None:
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[(b"cookie", b"sima_session=synthetic-current-session")],
        )
        self.assertEqual(response["status"], 403)
        self.assertEqual(self.sessions.revoke_calls, [])
        self.assertNotIn(b"set-cookie", response_headers(response))

    def test_logout_accepts_same_origin_referer_when_origin_header_is_absent(self) -> None:
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[
                (b"cookie", b"sima_session=synthetic-current-session"),
                (b"referer", b"http://127.0.0.1:4173/workspace?tab=synthetic"),
            ],
        )
        self.assertEqual(response["status"], 204)
        self.assertEqual(self.sessions.revoke_calls, ["synthetic-current-session"])

    def test_logout_clears_browser_cookie_when_server_revocation_fails(self) -> None:
        self.sessions.fail_revoke = True
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[(b"cookie", b"sima_session=synthetic-current-session"), (b"origin", b"http://127.0.0.1:4173")],
        )
        self.assertEqual(response["status"], 503)
        self.assertEqual(self.sessions.revoke_calls, ["synthetic-current-session"])
        cookies = b";".join(response_headers(response)[b"set-cookie"])
        self.assertIn(b"sima_session=", cookies)
        self.assertIn(b"Max-Age=0", cookies)
        self.assertNotIn(b"x-sima-logout-url", response_headers(response))

    def test_logout_still_clears_local_session_when_provider_is_unavailable(self) -> None:
        async def broken_loader(_settings: Settings) -> dict[str, str]:
            raise RuntimeError("synthetic provider error")

        self.app = create_app(
            self.settings,
            session_store=self.sessions,  # type: ignore[arg-type]
            oidc_metadata_loader=broken_loader,
        )
        response = self.call(
            "/v1/auth/logout",
            method="POST",
            headers=[(b"cookie", b"sima_session=synthetic-current-session"), (b"origin", b"http://127.0.0.1:4173")],
        )
        self.assertEqual(response["status"], 204)
        self.assertEqual(self.sessions.revoke_calls, ["synthetic-current-session"])
        self.assertNotIn(b"x-sima-logout-url", response_headers(response))

    def test_discovery_rejects_cross_origin_and_missing_endpoints(self) -> None:
        with self.assertRaises(OIDCProviderUnavailable):
            _validate_metadata(
                METADATA["issuer"],
                {**METADATA, "authorization_endpoint": "https://attacker.synthetic.invalid/authorize"},
                allow_loopback_http=False,
            )
        with self.assertRaises(OIDCProviderUnavailable):
            _validate_metadata(
                METADATA["issuer"],
                {"issuer": METADATA["issuer"]},
                allow_loopback_http=False,
            )

    def test_authlib_pkce_client_emits_s256_without_verifier_in_authorization_url(self) -> None:
        verifier = "synthetic-pkce-verifier-0123456789abcdefghijklmnopqrstuvwxyz-0123456789"
        async def check() -> None:
            client = AsyncOAuth2Client(
                "synthetic-client",
                None,
                scope="openid",
                code_challenge_method="S256",
                follow_redirects=False,
                trust_env=False,
                timeout=5.0,
            )
            try:
                url, state = client.create_authorization_url(
                    METADATA["authorization_endpoint"],
                    redirect_uri="http://127.0.0.1:4173/v1/auth/callback",
                    state="s" * 43,
                    nonce="n" * 43,
                    code_verifier=verifier,
                )
                query = parse_qs(urlsplit(url).query)
                expected = base64.urlsafe_b64encode(
                    hashlib.sha256(verifier.encode("ascii")).digest()
                ).rstrip(b"=").decode("ascii")
                self.assertEqual(state, "s" * 43)
                self.assertEqual(query["code_challenge"], [expected])
                self.assertEqual(query["code_challenge_method"], ["S256"])
                self.assertNotIn(verifier, url)
            finally:
                await client.aclose()
        asyncio.run(check())


if __name__ == "__main__":
    unittest.main()
