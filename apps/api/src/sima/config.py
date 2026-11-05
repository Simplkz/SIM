from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


_ALLOWED_ENVIRONMENTS = frozenset({"development", "test", "staging", "production"})
_ALLOWED_LOG_LEVELS = frozenset({"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"})
_DATABASE_ENVIRONMENTS = frozenset({"staging", "production"})


class ConfigurationError(ValueError):
    """Raised when startup configuration is invalid without exposing its values."""


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str
    log_level: str
    database_url: str | None

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if environ is None else environ

        environment = source.get("SIMA_ENV", "development").strip().lower()
        if environment not in _ALLOWED_ENVIRONMENTS:
            allowed = ", ".join(sorted(_ALLOWED_ENVIRONMENTS))
            raise ConfigurationError(f"SIMA_ENV must be one of: {allowed}")

        log_level = source.get("SIMA_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in _ALLOWED_LOG_LEVELS:
            allowed = ", ".join(sorted(_ALLOWED_LOG_LEVELS))
            raise ConfigurationError(f"SIMA_LOG_LEVEL must be one of: {allowed}")

        database_url = source.get("SIMA_DATABASE_URL", "").strip() or None
        if database_url is not None and not database_url.startswith(
            ("postgres://", "postgresql://", "postgresql+")
        ):
            raise ConfigurationError(
                "SIMA_DATABASE_URL must use a PostgreSQL connection scheme"
            )
        if environment in _DATABASE_ENVIRONMENTS and database_url is None:
            raise ConfigurationError(
                f"SIMA_DATABASE_URL is required when SIMA_ENV={environment}"
            )

        return cls(
            environment=environment,
            log_level=log_level,
            database_url=database_url,
        )
