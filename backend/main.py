"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.calendar import router as calendar_router
from backend.knowledge import router as knowledge_router
from backend.prayer import router

app = FastAPI(
    title="Islamic Companion API",
    version="1.3.0",
    description="Prayer times, current prayer status, Qibla direction, Islamic knowledge ticker, and Ramadan calendar downloads.",
    docs_url="/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(calendar_router)
app.include_router(knowledge_router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "running", "service": "islamic-companion-api"}


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    return JSONResponse({"status": "healthy", "service": "islamic-companion-api"})
