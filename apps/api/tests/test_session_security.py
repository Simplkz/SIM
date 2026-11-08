from __future__ import annotations

import hashlib
import hmac
import unittest

from sima.config import Settings
from sima.sessions import SessionStore


class SessionDigestTests(unittest.TestCase):
    def test_session_hash_is_keyed_when_session_secret_is_configured(self) -> None:
        token = "synthetic-opaque-session-token"
        secret = "synthetic-session-secret-at-least-32-bytes"
        store = SessionStore(Settings(
            environment="test",
            log_level="INFO",
            database_url=None,
            session_secret=secret,
        ))
        expected = hmac.new(secret.encode(), token.encode("ascii"), hashlib.sha256).digest()
        self.assertEqual(store._session_digest(token), expected)
        self.assertNotEqual(store._session_digest(token), hashlib.sha256(token.encode()).digest())

    def test_non_ascii_session_tokens_fail_closed(self) -> None:
        store = SessionStore(Settings(environment="test", log_level="INFO", database_url=None))
        self.assertEqual(store._session_digest("synthetic-☃"), b"");
