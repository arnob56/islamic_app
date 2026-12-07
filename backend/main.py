"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from backend.prayer import router

app = FastAPI(
    title="Islamic Companion API",
    version="1.1.0",
    description="Prayer times, current prayer status, and Qibla direction.",
    docs_url="/docs",
    redoc_url=None,
)
app.include_router(router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "running", "service": "islamic-companion-api"}


@app.get("/health", tags=["Health"])
def health_check():
    return JSONResponse({"status": "healthy"})
