from __future__ import annotations

import time
import unittest
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from sima.config import Settings
from sima.oidc import InvalidIdentityToken, OIDCVerifier


def _b64url_integer(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return jwt.utils.base64url_encode(raw).decode("ascii")


class StaticJwks:
    def __init__(self, jwk: dict[str, Any]) -> None:
        self.jwk = jwk

    def key_for(self, kid: str) -> dict[str, Any]:
        if kid != self.jwk["kid"]:
            raise InvalidIdentityToken("unknown signing key")
        return self.jwk


class OIDCVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = cls.private_key.public_key().public_numbers()
        cls.jwk = {
            "kty": "RSA",
            "use": "sig",
            "alg": "RS256",
            "kid": "synthetic-key",
            "n": _b64url_integer(public.n),
            "e": _b64url_integer(public.e),
        }
        cls.settings = Settings(
            environment="test",
            log_level="INFO",
            database_url=None,
            oidc_issuer="https://issuer.synthetic.invalid",
            oidc_audience="sima-api",
            oidc_jwks_url="https://issuer.synthetic.invalid/jwks",
        )
        cls.verifier = OIDCVerifier(cls.settings, StaticJwks(cls.jwk))

    def token(self, **overrides: Any) -> str:
        now = int(time.time())
        claims: dict[str, Any] = {
            "iss": self.settings.oidc_issuer,
            "sub": "synthetic-subject",
            "aud": self.settings.oidc_audience,
            "iat": now,
            "exp": now + 300,
            "nonce": "synthetic-nonce",
        }
        claims.update(overrides)
        return jwt.encode(
            claims,
            self.private_key,
            algorithm="RS256",
            headers={"kid": self.jwk["kid"]},
        )

    def test_verifies_signature_issuer_audience_and_lifetime(self) -> None:
        principal = self.verifier.verify(self.token())
        self.assertEqual(principal.issuer, self.settings.oidc_issuer)
        self.assertEqual(principal.subject, "synthetic-subject")
        self.assertGreater(principal.expires_at.timestamp(), time.time())

    def test_rejects_wrong_issuer(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(iss="https://attacker.synthetic.invalid"))

    def test_rejects_wrong_audience(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(aud="other-api"))

    def test_multiple_audiences_require_matching_authorized_party(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(aud=[self.settings.oidc_audience, "other-client"]))
        principal = self.verifier.verify(self.token(
            aud=[self.settings.oidc_audience, "other-client"],
            azp=self.settings.oidc_audience,
        ))
        self.assertEqual(principal.subject, "synthetic-subject")

    def test_rejects_mismatched_authorized_party(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(azp="other-client"))

    def test_rejects_expired_token(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(exp=int(time.time()) - 120))

    def test_rejects_unsupported_algorithm(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(jwt.encode(
                {"iss": self.settings.oidc_issuer, "sub": "synthetic"},
                "synthetic-secret",
                algorithm="HS256",
            ))

    def test_rejects_unknown_key(self) -> None:
        token = jwt.encode(
            {
                "iss": self.settings.oidc_issuer,
                "sub": "synthetic-subject",
                "aud": self.settings.oidc_audience,
                "iat": int(time.time()),
                "exp": int(time.time()) + 300,
            },
            self.private_key,
            algorithm="RS256",
            headers={"kid": "unknown-key"},
        )
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(token)

    def test_rejects_missing_required_subject(self) -> None:
        with self.assertRaises(InvalidIdentityToken):
            self.verifier.verify(self.token(sub=""))

    def test_rejects_missing_or_wrong_nonce(self) -> None:
        for claims in ({"nonce": None}, {"nonce": "x" * 513}):
            with self.subTest(claims=claims):
                with self.assertRaises(InvalidIdentityToken):
                    self.verifier.verify(self.token(**claims))
