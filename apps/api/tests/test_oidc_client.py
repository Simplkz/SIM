from __future__ import annotations

import base64
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from sima.config import Settings
from sima.oidc import JwksUnavailable
from sima.oidc_client import OIDCClient


class OIDCClientTests(unittest.TestCase):
    def settings(self, *, secret: str | None = None) -> Settings:
        return Settings(
            environment="test",
            log_level="INFO",
            database_url=None,
            oidc_issuer="https://issuer.synthetic.invalid/realms/sim-dev",
            oidc_audience="sim-web",
            oidc_jwks_url="https://issuer.synthetic.invalid/realms/sim-dev/certs",
            oidc_client_id="sim-web",
            oidc_client_secret=secret,
            oidc_redirect_uri="https://sim.synthetic.invalid/v1/auth/callback",
            oidc_post_logout_redirect_uri="https://sim.synthetic.invalid/",
            session_secret="synthetic-session-secret-32-bytes-min",
        )

    def metadata(self) -> dict[str, str]:
        return {
            "issuer": "https://issuer.synthetic.invalid/realms/sim-dev",
            "authorization_endpoint": "https://issuer.synthetic.invalid/realms/sim-dev/auth",
            "token_endpoint": "https://issuer.synthetic.invalid/realms/sim-dev/token",
            "end_session_endpoint": "https://issuer.synthetic.invalid/realms/sim-dev/logout",
        }

    def test_pkce_s256_matches_rfc7636_example(self) -> None:
        self.assertEqual(
            OIDCClient.code_challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"),
            "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
        )

    def test_authorization_request_has_state_nonce_and_pkce_without_client_secret(self) -> None:
        client = OIDCClient(self.settings(secret="synthetic-only-client-secret"))
        with patch.object(client, "_read_json", return_value=self.metadata()):
            url = client.authorization_url(
                state="synthetic-state-value",
                nonce="synthetic-nonce-value",
                code_challenge=client.code_challenge(
                    "synthetic-verifier-value-which-is-long-enough"
                ),
            )
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["response_type"], ["code"])
        self.assertEqual(query["client_id"], ["sim-web"])
        self.assertEqual(query["state"], ["synthetic-state-value"])
        self.assertEqual(query["nonce"], ["synthetic-nonce-value"])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertNotIn("client_secret", query)
        self.assertNotIn("synthetic-only-client-secret", url)

    def test_code_exchange_sends_verifier_and_secret_only_server_side(self) -> None:
        client = OIDCClient(self.settings(secret="synthetic-only-client-secret"))
        response_token = "synthetic.jwt.token.value.with.minimum.length"
        with patch.object(
            client,
            "_read_json",
            side_effect=[self.metadata(), {"id_token": response_token}],
        ) as read_json:
            result = client.exchange_code(
                "synthetic-authorization-code",
                "synthetic-verifier-value-which-is-long-enough",
            )
        self.assertEqual(result, response_token)
        args, kwargs = read_json.call_args_list[-1]
        endpoint = args[0]
        form = parse_qs(kwargs["body"].decode("ascii"))
        self.assertEqual(endpoint, self.metadata()["token_endpoint"])
        self.assertEqual(form["grant_type"], ["authorization_code"])
        self.assertEqual(form["code"], ["synthetic-authorization-code"])
        self.assertEqual(
            form["code_verifier"],
            ["synthetic-verifier-value-which-is-long-enough"],
        )
        self.assertEqual(form["client_id"], ["sim-web"])
        self.assertNotIn("synthetic-only-client-secret", kwargs["body"].decode("ascii"))
        expected = base64.b64encode(
            b"sim-web:synthetic-only-client-secret"
        ).decode("ascii")
        self.assertEqual(kwargs["headers"]["Authorization"], "Basic " + expected)
        self.assertNotIn("synthetic-only-client-secret", endpoint)

    def test_metadata_rejects_issuer_mismatch_and_cross_origin_endpoints(self) -> None:
        client = OIDCClient(self.settings())
        wrong_issuer = self.metadata()
        wrong_issuer["issuer"] = "https://other.synthetic.invalid/realms/sim-dev"
        with patch.object(client, "_read_json", return_value=wrong_issuer):
            with self.assertRaises(JwksUnavailable):
                client.metadata()

        cross_origin = self.metadata()
        cross_origin["authorization_endpoint"] = "http://127.0.0.1:9090/steal"
        with patch.object(client, "_read_json", return_value=cross_origin):
            with self.assertRaises(JwksUnavailable):
                client.metadata()

    def test_logout_uses_discovered_origin_and_fixed_return_uri(self) -> None:
        client = OIDCClient(self.settings())
        with patch.object(client, "_read_json", return_value=self.metadata()):
            url = client.logout_url()
        parsed = urlsplit(url)
        self.assertEqual(parsed.netloc, "issuer.synthetic.invalid")
        query = parse_qs(parsed.query)
        self.assertEqual(query["client_id"], ["sim-web"])
        self.assertEqual(
            query["post_logout_redirect_uri"],
            ["https://sim.synthetic.invalid/"],
        )
