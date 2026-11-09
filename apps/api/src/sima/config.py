from __future__ import annotations

import ipaddress
import os
import re
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit


_ALLOWED_ENVIRONMENTS = frozenset({"development", "test", "staging", "production"})
_ALLOWED_LOG_LEVELS = frozenset({"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"})
_DATABASE_ENVIRONMENTS = frozenset({"staging", "production"})
_OIDC_ENVIRONMENTS = frozenset({"staging", "production"})


class ConfigurationError(ValueError):
    """Raised when startup configuration is invalid without exposing its values."""


def _trusted_url(value: str, *, name: str, allow_loopback_http: bool) -> str:
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        _ = parsed.port
    except ValueError:
        raise ConfigurationError(f"{name} must be a valid HTTPS URL") from None

    loopback = False
    if host:
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host.lower() == "localhost"

    valid_scheme = parsed.scheme == "https" or (
        allow_loopback_http and parsed.scheme == "http" and loopback
    )
    if (
        not valid_scheme
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ConfigurationError(f"{name} must be a valid HTTPS URL")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str
    log_level: str
    database_url: str | None
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None
    session_ttl_seconds: int = 28800
    session_cookie_name: str = "sima_session"
    oidc_challenge_cookie_name: str = "sima_oidc_challenge"
    synthetic_m2_enabled: bool = False

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if environ is None else environ

        environment = source.get("SIMA_ENV", "development").strip().lower()
        if environment not in _ALLOWED_ENVIRONMENTS:
            allowed = ", ".join(sorted(_ALLOWED_ENVIRONMENTS))
            raise ConfigurationError(f"SIMA_ENV must be one of: {allowed}")

        log_level = source.get("SIMA_LOG_LEVEL", "INFO").strip().upper()
        synthetic_raw = source.get("SIMA_ENABLE_SYNTHETIC_M2", "false").strip().lower()
        if synthetic_raw not in {"true", "false"}:
            raise ConfigurationError("SIMA_ENABLE_SYNTHETIC_M2 must be true or false")
        synthetic_m2_enabled = synthetic_raw == "true"
        if synthetic_m2_enabled and environment not in {"development", "test"}:
            raise ConfigurationError("SIMA_ENABLE_SYNTHETIC_M2 is allowed only in development/test")
        if log_level not in _ALLOWED_LOG_LEVELS:
            allowed = ", ".join(sorted(_ALLOWED_LOG_LEVELS))
            raise ConfigurationError(f"SIMA_LOG_LEVEL must be one of: {allowed}")

        database_url = source.get("SIMA_DATABASE_URL", "").strip() or None
        if database_url is not None:
            try:
                parsed_database_url = urlsplit(database_url)
                _ = parsed_database_url.port
            except ValueError:
                raise ConfigurationError(
                    "SIMA_DATABASE_URL must be a valid PostgreSQL URL with a database name"
                ) from None

            is_postgresql = parsed_database_url.scheme in {"postgres", "postgresql"} or (
                parsed_database_url.scheme.startswith("postgresql+")
            )
            if (
                not is_postgresql
                or not parsed_database_url.hostname
                or not parsed_database_url.path.strip("/")
            ):
                raise ConfigurationError(
                    "SIMA_DATABASE_URL must be a valid PostgreSQL URL with a database name"
                )
        if environment in _DATABASE_ENVIRONMENTS and database_url is None:
            raise ConfigurationError(
                f"SIMA_DATABASE_URL is required when SIMA_ENV={environment}"
            )

        issuer = source.get("SIMA_OIDC_ISSUER", "").strip() or None
        audience = source.get("SIMA_OIDC_AUDIENCE", "").strip() or None
        jwks_url = source.get("SIMA_OIDC_JWKS_URL", "").strip() or None
        oidc_values = (issuer, audience, jwks_url)
        if any(oidc_values) and not all(oidc_values):
            raise ConfigurationError(
                "SIMA_OIDC_ISSUER, SIMA_OIDC_AUDIENCE, and SIMA_OIDC_JWKS_URL must be configured together"
            )
        if environment in _OIDC_ENVIRONMENTS and not all(oidc_values):
            raise ConfigurationError(
                f"OIDC verification settings are required when SIMA_ENV={environment}"
            )
        if issuer is not None:
            issuer = _trusted_url(
                issuer,
                name="SIMA_OIDC_ISSUER",
                allow_loopback_http=environment in {"development", "test"},
            )
            jwks_url = _trusted_url(
                jwks_url or "",
                name="SIMA_OIDC_JWKS_URL",
                allow_loopback_http=environment in {"development", "test"},
            )
            if len(issuer) > 2048 or len(jwks_url) > 2048:
                raise ConfigurationError("OIDC URLs exceed the configured length limit")
            if len(audience or "") > 512:
                raise ConfigurationError("SIMA_OIDC_AUDIENCE exceeds the configured length limit")

        try:
            session_ttl = int(source.get("SIMA_SESSION_TTL_SECONDS", "28800"))
        except ValueError:
            raise ConfigurationError("SIMA_SESSION_TTL_SECONDS must be an integer") from None
        if not 900 <= session_ttl <= 86400:
            raise ConfigurationError("SIMA_SESSION_TTL_SECONDS must be between 900 and 86400")

        cookie_name = source.get("SIMA_SESSION_COOKIE_NAME", "sima_session").strip()
        challenge_cookie = source.get(
            "SIMA_OIDC_CHALLENGE_COOKIE_NAME", "sima_oidc_challenge"
        ).strip()
        if any(
            not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value)
            for value in (cookie_name, challenge_cookie)
        ):
            raise ConfigurationError("Authentication cookie name is invalid")

        return cls(
            environment=environment,
            log_level=log_level,
            database_url=database_url,
            oidc_issuer=issuer,
            oidc_audience=audience,
            oidc_jwks_url=jwks_url,
            session_ttl_seconds=session_ttl,
            session_cookie_name=cookie_name,
            oidc_challenge_cookie_name=challenge_cookie,
            synthetic_m2_enabled=synthetic_m2_enabled,
        )
