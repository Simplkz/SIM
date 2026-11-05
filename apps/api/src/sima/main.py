from fastapi import FastAPI

app = FastAPI(
    title="SIMA API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.get("/health/live", include_in_schema=False)
async def liveness() -> dict[str, str]:
    """Process liveness only; this does not assert database or tenant readiness."""
    return {"status": "ok"}
