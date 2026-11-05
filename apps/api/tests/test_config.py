import unittest

from sima.config import ConfigurationError, Settings


class SettingsTests(unittest.TestCase):
    def test_development_defaults_do_not_require_external_services(self) -> None:
        settings = Settings.from_environment({})

        self.assertEqual(settings.environment, "development")
        self.assertEqual(settings.log_level, "INFO")
        self.assertIsNone(settings.database_url)

    def test_environment_and_log_level_are_validated(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "SIMA_ENV"):
            Settings.from_environment({"SIMA_ENV": "prod"})

        with self.assertRaisesRegex(ConfigurationError, "SIMA_LOG_LEVEL"):
            Settings.from_environment({"SIMA_LOG_LEVEL": "TRACE"})

    def test_staging_and_production_require_database_configuration(self) -> None:
        for environment in ("staging", "production"):
            with self.subTest(environment=environment):
                with self.assertRaisesRegex(
                    ConfigurationError, "SIMA_DATABASE_URL is required"
                ):
                    Settings.from_environment({"SIMA_ENV": environment})

    def test_database_url_must_be_a_well_formed_postgresql_url(self) -> None:
        for url in (
            "https://not-a-database.invalid",
            "postgresql+://bad",
            "postgresql://localhost",
            "postgresql://[invalid/sima",
            "postgresql://localhost:99999/sima",
        ):
            with self.subTest(url=url):
                with self.assertRaisesRegex(ConfigurationError, "valid PostgreSQL URL"):
                    Settings.from_environment(
                        {"SIMA_ENV": "development", "SIMA_DATABASE_URL": url}
                    )

    def test_valid_postgresql_configuration_is_accepted(self) -> None:
        settings = Settings.from_environment(
            {
                "SIMA_ENV": "staging",
                "SIMA_LOG_LEVEL": "warning",
                "SIMA_DATABASE_URL": "postgresql://user:pass@localhost/sima",
            }
        )

        self.assertEqual(settings.environment, "staging")
        self.assertEqual(settings.log_level, "WARNING")
        self.assertEqual(
            settings.database_url, "postgresql://user:pass@localhost/sima"
        )


if __name__ == "__main__":
    unittest.main()
