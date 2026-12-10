"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from backend.calendar import router as calendar_router
from backend.prayer import router

app = FastAPI(
    title="Islamic Companion API",
    version="1.2.0",
    description="Prayer times, current prayer status, Qibla direction, and Ramadan calendar downloads.",
    docs_url="/docs",
    redoc_url=None,
)
app.include_router(router)
app.include_router(calendar_router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "running", "service": "islamic-companion-api"}


@app.get("/health", tags=["Health"])
def health_check():
    return JSONResponse({"status": "healthy"})
