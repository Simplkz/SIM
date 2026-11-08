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

    local_keycloak = host is not None and host.lower() == "keycloak" and parsed.port == 8080
    valid_scheme = parsed.scheme == "https" or (
        allow_loopback_http and parsed.scheme == "http" and (loopback or local_keycloak)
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
    oidc_client_id: str | None = None
    oidc_client_secret: str | None = None
    oidc_redirect_uri: str | None = None
    oidc_post_logout_redirect_uri: str | None = None
    oidc_discovery_url: str | None = None
    oidc_token_endpoint: str | None = None
    session_secret: str | None = None
    session_ttl_seconds: int = 28800
    session_cookie_name: str = "sima_session"
    oidc_challenge_cookie_name: str = "sima_oidc_challenge"
    oidc_pkce_cookie_name: str = "sima_oidc_pkce"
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

        issuer = (source.get("OIDC_ISSUER", "").strip()
                  or source.get("SIMA_OIDC_ISSUER", "").strip() or None)
        client_id = (source.get("OIDC_CLIENT_ID", "").strip()
                     or source.get("SIMA_OIDC_CLIENT_ID", "").strip() or None)
        legacy_audience = source.get("SIMA_OIDC_AUDIENCE", "").strip() or None
        if client_id and legacy_audience and client_id != legacy_audience:
            raise ConfigurationError("OIDC_CLIENT_ID must match SIMA_OIDC_AUDIENCE")
        audience = client_id or legacy_audience
        jwks_url = (source.get("OIDC_JWKS_URL", "").strip()
                    or source.get("SIMA_OIDC_JWKS_URL", "").strip() or None)
        client_secret = source.get("OIDC_CLIENT_SECRET", "").strip() or None
        redirect_uri = source.get("OIDC_REDIRECT_URI", "").strip() or None
        post_logout_uri = source.get("OIDC_POST_LOGOUT_REDIRECT_URI", "").strip() or None
        discovery_url = (source.get("OIDC_DISCOVERY_URL", "").strip()
                         or source.get("SIMA_OIDC_DISCOVERY_URL", "").strip() or None)
        token_endpoint = (source.get("OIDC_TOKEN_ENDPOINT", "").strip()
                          or source.get("SIMA_OIDC_TOKEN_ENDPOINT", "").strip() or None)
        session_secret = (source.get("SESSION_SECRET", "").strip()
                          or source.get("SIMA_SESSION_SECRET", "").strip() or None)
        oidc_values = (issuer, audience, jwks_url)
        if any(oidc_values) and not all(oidc_values):
            raise ConfigurationError(
                "SIMA_OIDC_ISSUER, SIMA_OIDC_AUDIENCE, and SIMA_OIDC_JWKS_URL must be configured together"
            )
        browser_required = (client_id, redirect_uri, post_logout_uri, session_secret)
        browser_started = any((client_id, redirect_uri, post_logout_uri, discovery_url,
                               token_endpoint, client_secret, session_secret))
        if browser_started and not all(browser_required):
            raise ConfigurationError(
                "OIDC_CLIENT_ID, OIDC_REDIRECT_URI, OIDC_POST_LOGOUT_REDIRECT_URI, and SESSION_SECRET are required together"
            )
        if environment in _OIDC_ENVIRONMENTS and not all(oidc_values):
            raise ConfigurationError(
                f"OIDC verification settings are required when SIMA_ENV={environment}"
            )
        if environment in _OIDC_ENVIRONMENTS and not all(browser_required):
            raise ConfigurationError(
                f"OIDC browser settings are required when SIMA_ENV={environment}"
            )
        if session_secret is not None and len(session_secret.encode("utf-8")) < 32:
            raise ConfigurationError("SESSION_SECRET must contain at least 32 UTF-8 bytes")
        if client_secret is not None and len(client_secret) > 4096:
            raise ConfigurationError("OIDC_CLIENT_SECRET exceeds the configured length limit")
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
                raise ConfigurationError("OIDC_CLIENT_ID exceeds the configured length limit")
        if client_id is not None and not re.fullmatch(r"[A-Za-z0-9._:-]{1,512}", client_id):
            raise ConfigurationError("OIDC_CLIENT_ID is invalid")
        for name, value in (
            ("OIDC_REDIRECT_URI", redirect_uri),
            ("OIDC_POST_LOGOUT_REDIRECT_URI", post_logout_uri),
            ("SIMA_OIDC_DISCOVERY_URL", discovery_url),
            ("SIMA_OIDC_TOKEN_ENDPOINT", token_endpoint),
        ):
            if value is not None:
                _trusted_url(value, name=name, allow_loopback_http=environment in {"development", "test"})
                if len(value) > 2048:
                    raise ConfigurationError(f"{name} exceeds the configured length limit")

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
        pkce_cookie = source.get("SIMA_OIDC_PKCE_COOKIE_NAME", "sima_oidc_pkce").strip()
        if any(
            not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value)
            for value in (cookie_name, challenge_cookie, pkce_cookie)
        ):
            raise ConfigurationError("Authentication cookie name is invalid")

        return cls(
            environment=environment,
            log_level=log_level,
            database_url=database_url,
            oidc_issuer=issuer,
            oidc_audience=audience,
            oidc_jwks_url=jwks_url,
            oidc_client_id=client_id,
            oidc_client_secret=client_secret,
            oidc_redirect_uri=redirect_uri,
            oidc_post_logout_redirect_uri=post_logout_uri,
            oidc_discovery_url=discovery_url,
            oidc_token_endpoint=token_endpoint,
            session_secret=session_secret,
            session_ttl_seconds=session_ttl,
            session_cookie_name=cookie_name,
            oidc_challenge_cookie_name=challenge_cookie,
            oidc_pkce_cookie_name=pkce_cookie,
            synthetic_m2_enabled=synthetic_m2_enabled,
        )
