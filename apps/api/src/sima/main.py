from fastapi import FastAPI
from fastapi.responses import JSONResponse

from sima.config import Settings
from sima.database_probe import database_tcp_reachable
from sima.middleware import SecurityHeadersMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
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

    @app.get("/health/live", include_in_schema=False)
    async def liveness() -> dict[str, str]:
        """Process liveness only; this does not assert database or tenant readiness."""
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    async def readiness() -> JSONResponse:
        """Check database endpoint reachability without exposing connection details."""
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
