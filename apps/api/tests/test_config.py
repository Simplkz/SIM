import unittest

from sima.config import ConfigurationError, Settings


class SettingsTests(unittest.TestCase):
    def test_development_defaults_do_not_require_external_services(self) -> None:
        settings = Settings.from_environment({})
        self.assertEqual(settings.environment, "development")
        self.assertEqual(settings.log_level, "INFO")
        self.assertIsNone(settings.database_url)
        self.assertIsNone(settings.oidc_issuer)

    def test_environment_and_log_level_are_validated(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "SIMA_ENV"):
            Settings.from_environment({"SIMA_ENV": "prod"})
        with self.assertRaisesRegex(ConfigurationError, "SIMA_LOG_LEVEL"):
            Settings.from_environment({"SIMA_LOG_LEVEL": "TRACE"})

    def test_staging_and_production_require_database_and_oidc_settings(self) -> None:
        for environment in ("staging", "production"):
            with self.subTest(environment=environment):
                with self.assertRaisesRegex(ConfigurationError, "SIMA_DATABASE_URL is required"):
                    Settings.from_environment({"SIMA_ENV": environment})
                values = {
                    "SIMA_ENV": environment,
                    "SIMA_DATABASE_URL": "postgresql://app:synthetic@db.invalid/sima",
                }
                with self.assertRaisesRegex(ConfigurationError, "OIDC verification settings are required"):
                    Settings.from_environment(values)

    def test_database_url_must_be_a_well_formed_postgresql_url(self) -> None:
        for url in ("https://not-a-database.invalid", "postgresql+://bad",
                    "postgresql://localhost", "postgresql://[invalid/sima",
                    "postgresql://localhost:99999/sima"):
            with self.subTest(url=url):
                with self.assertRaisesRegex(ConfigurationError, "valid PostgreSQL URL"):
                    Settings.from_environment({"SIMA_DATABASE_URL": url})

    def test_oidc_configuration_is_complete_and_tls_protected(self) -> None:
        base = {
            "SIMA_ENV": "test",
            "SIMA_OIDC_ISSUER": "https://issuer.synthetic.invalid/",
            "SIMA_OIDC_AUDIENCE": "sima-api",
            "SIMA_OIDC_JWKS_URL": "https://issuer.synthetic.invalid/keys",
        }
        settings = Settings.from_environment(base)
        self.assertEqual(settings.oidc_issuer, base["SIMA_OIDC_ISSUER"].rstrip("/"))
        self.assertEqual(settings.oidc_audience, "sima-api")
        self.assertEqual(settings.session_ttl_seconds, 28800)
        self.assertEqual(settings.oidc_challenge_cookie_name, "sima_oidc_challenge")

        with self.assertRaisesRegex(ConfigurationError, "configured together"):
            Settings.from_environment({"SIMA_ENV": "test", "SIMA_OIDC_ISSUER": "https://issuer.invalid"})
        for key, value in (("SIMA_OIDC_ISSUER", "http://issuer.invalid"),
                           ("SIMA_OIDC_JWKS_URL", "http://issuer.invalid/keys"),
                           ("SIMA_OIDC_JWKS_URL", "https://other.invalid/keys?token=synthetic")):
            values = dict(base)
            values[key] = value
            with self.subTest(key=key, value=value):
                with self.assertRaises(ConfigurationError):
                    Settings.from_environment(values)

    def test_local_loopback_http_is_allowed_only_in_development_and_test(self) -> None:
        values = {
            "SIMA_ENV": "test",
            "SIMA_OIDC_ISSUER": "http://127.0.0.1:9000",
            "SIMA_OIDC_AUDIENCE": "sima-api",
            "SIMA_OIDC_JWKS_URL": "http://127.0.0.1:9000/keys",
        }
        Settings.from_environment(values)
        values["SIMA_ENV"] = "staging"
        values["SIMA_DATABASE_URL"] = "postgresql://app:synthetic@db.invalid/sima"
        with self.assertRaises(ConfigurationError):
            Settings.from_environment(values)

    def test_browser_oidc_configuration_is_complete_and_secret_is_bounded(self) -> None:
        values = {
            "SIMA_ENV": "test",
            "OIDC_ISSUER": "https://login.synthetic.invalid",
            "OIDC_CLIENT_ID": "synthetic-client",
            "OIDC_REDIRECT_URI": "http://localhost:3000/v1/auth/callback",
            "OIDC_POST_LOGOUT_REDIRECT_URI": "http://localhost:3000/",
            "SESSION_SECRET": "synthetic-session-secret-with-32-bytes",
        }
        settings = Settings.from_environment(values)
        self.assertTrue(settings.browser_oidc_enabled)
        self.assertEqual(settings.oidc_issuer, "https://login.synthetic.invalid")
        self.assertEqual(settings.oidc_audience, "synthetic-client")
        self.assertIsNone(settings.oidc_client_secret)

        with self.assertRaisesRegex(ConfigurationError, "required together"):
            Settings.from_environment({
                "SIMA_ENV": "test",
                "OIDC_ISSUER": "https://login.synthetic.invalid",
                "OIDC_CLIENT_ID": "synthetic-client",
            })
        for key, value in (
            ("OIDC_REDIRECT_URI", "http://localhost:3000/other"),
            ("OIDC_REDIRECT_URI", "http://127.0.0.1:4173/api/auth/callback/zitadel/extra"),
            ("OIDC_POST_LOGOUT_REDIRECT_URI", "https://user:pass@app.synthetic.invalid/"),
            ("SESSION_SECRET", "short"),
        ):
            invalid = dict(values)
            invalid[key] = value
            with self.subTest(key=key):
                with self.assertRaises(ConfigurationError):
                    Settings.from_environment(invalid)

    def test_owner_supplied_zitadel_loopback_values_are_accepted_without_secret(self) -> None:
        values = {
            "SIMA_ENV": "development",
            "OIDC_ISSUER": "https://sim-dev-ukf4rh.eu1.zitadel.cloud",
            "OIDC_CLIENT_ID": "398843507055387737",
            "OIDC_REDIRECT_URI": "http://127.0.0.1:4173/api/auth/callback/zitadel",
            "OIDC_POST_LOGOUT_REDIRECT_URI": "http://127.0.0.1:4173/",
            "SESSION_SECRET": "synthetic-session-secret-with-at-least-32-bytes",
        }
        settings = Settings.from_environment(values)
        self.assertTrue(settings.browser_oidc_enabled)
        self.assertEqual(settings.oidc_issuer, values["OIDC_ISSUER"])
        self.assertEqual(settings.oidc_audience, values["OIDC_CLIENT_ID"])
        self.assertEqual(settings.oidc_redirect_uri, values["OIDC_REDIRECT_URI"])
        self.assertIsNone(settings.oidc_client_secret)

    def test_browser_and_legacy_token_exchange_modes_cannot_be_enabled_together(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "cannot be combined"):
            Settings.from_environment({
                "SIMA_ENV": "test",
                "OIDC_ISSUER": "https://login.synthetic.invalid",
                "OIDC_CLIENT_ID": "synthetic-client",
                "OIDC_REDIRECT_URI": "http://localhost:3000/v1/auth/callback",
                "OIDC_POST_LOGOUT_REDIRECT_URI": "http://localhost:3000/",
                "SESSION_SECRET": "synthetic-session-secret-with-32-bytes",
                "SIMA_OIDC_ISSUER": "https://login.synthetic.invalid",
                "SIMA_OIDC_AUDIENCE": "synthetic-client",
                "SIMA_OIDC_JWKS_URL": "https://login.synthetic.invalid/oauth/v2/keys",
            })

    def test_canonical_and_legacy_oidc_values_cannot_conflict(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "conflicts"):
            Settings.from_environment({
                "SIMA_ENV": "test",
                "OIDC_ISSUER": "https://new.synthetic.invalid",
                "SIMA_OIDC_ISSUER": "https://old.synthetic.invalid",
                "OIDC_CLIENT_ID": "synthetic-client",
                "OIDC_REDIRECT_URI": "http://localhost:3000/v1/auth/callback",
                "OIDC_POST_LOGOUT_REDIRECT_URI": "http://localhost:3000/",
                "SESSION_SECRET": "synthetic-session-secret-with-32-bytes",
            })

    def test_synthetic_m2_flag_is_off_by_default_and_dev_test_only(self) -> None:
        self.assertFalse(Settings.from_environment({}).synthetic_m2_enabled)
        self.assertTrue(Settings.from_environment({
            "SIMA_ENV": "development",
            "SIMA_ENABLE_SYNTHETIC_M2": "true",
        }).synthetic_m2_enabled)
        self.assertTrue(Settings.from_environment({
            "SIMA_ENV": "test",
            "SIMA_ENABLE_SYNTHETIC_M2": "true",
        }).synthetic_m2_enabled)
        for environment in ("staging", "production"):
            with self.subTest(environment=environment):
                with self.assertRaisesRegex(ConfigurationError, "development/test"):
                    Settings.from_environment({
                        "SIMA_ENV": environment,
                        "SIMA_ENABLE_SYNTHETIC_M2": "true",
                    })
        with self.assertRaisesRegex(ConfigurationError, "true or false"):
            Settings.from_environment({"SIMA_ENABLE_SYNTHETIC_M2": "yes"})

    def test_session_lifetime_and_cookie_names_are_bounded(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "between 900 and 86400"):
            Settings.from_environment({"SIMA_SESSION_TTL_SECONDS": "30"})
        with self.assertRaisesRegex(ConfigurationError, "cookie name"):
            Settings.from_environment({"SIMA_SESSION_COOKIE_NAME": "bad name;value"})


if __name__ == "__main__":
    unittest.main()
