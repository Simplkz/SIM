from fastapi import FastAPI
from fastapi.responses import JSONResponse

from sima.auth_api import install_auth_routes
from sima.catalog_api import install_catalog_routes
from sima.config import Settings
from sima.database_probe import database_tcp_reachable
from sima.middleware import SecurityHeadersMiddleware
from sima.oidc import OIDCVerifier
from sima.oidc_client import OIDCClient
from sima.sessions import SessionStore
from sima.supplier_api import install_supplier_routes
from sima.synthetic_integration_api import install_synthetic_integration_routes


def create_app(
    settings: Settings | None = None,
    *,
    oidc_verifier: OIDCVerifier | None = None,
    session_store: SessionStore | None = None,
    oidc_client: OIDCClient | None = None,
) -> FastAPI:
    active_settings = settings or Settings.from_environment()
    app = FastAPI(
        title="SIMA API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = active_settings
    app.add_middleware(SecurityHeadersMiddleware)

    verifier = oidc_verifier
    if verifier is None and all(
        (active_settings.oidc_issuer, active_settings.oidc_audience, active_settings.oidc_jwks_url)
    ):
        verifier = OIDCVerifier(active_settings)
    sessions = session_store or (
        SessionStore(active_settings) if active_settings.database_url is not None else None
    )
    client = oidc_client
    if client is None and active_settings.oidc_client_id:
        client = OIDCClient(active_settings)
    install_auth_routes(app, active_settings, verifier, sessions, client)
    install_catalog_routes(app, active_settings, sessions)
    install_supplier_routes(app, active_settings, sessions)
    install_synthetic_integration_routes(app, active_settings, sessions)

    @app.get("/health/live", include_in_schema=False)
    async def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    async def readiness() -> JSONResponse:
        database_url = active_settings.database_url
        if database_url is None:
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "reason": "database_not_configured"},
            )
        if not await database_tcp_reachable(database_url):
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "reason": "database_unreachable"},
            )
        return JSONResponse(
            status_code=200,
            content={"status": "ready", "checks": {"database_tcp": "reachable"}},
        )

    return app


app = create_app()
