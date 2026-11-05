from fastapi import FastAPI
from fastapi.responses import JSONResponse

from sima.config import Settings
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
        """Stay not-ready until a real database connectivity check is implemented."""
        reason = (
            "database_not_configured"
            if active_settings.database_url is None
            else "database_probe_not_implemented"
        )
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": reason},
        )

    return app


app = create_app()
