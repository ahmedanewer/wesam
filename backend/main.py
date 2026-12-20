"""Wesam - FastAPI application.

Phase 1: dashboard, projects, real uploads with FFmpeg metadata, and the AI
configuration page with encrypted key storage.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import assistant, captions, editing, projects, reels, settings, smart, system, uploads
from .config import SETTINGS
from .video.analyzer import tools_status

logging.basicConfig(
    level=getattr(logging, SETTINGS.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("wesam")

@asynccontextmanager
async def lifespan(_: FastAPI):
    SETTINGS.ensure_dirs()
    from .api.deps import db

    db()
    tools = tools_status()
    if not (tools["ffmpeg"] and tools["ffprobe"]):
        log.warning("FFmpeg or ffprobe was not found. Uploads will fail until FFmpeg is on PATH.")
    from .api.editing import job_manager

    job_manager()  # marks jobs interrupted by a restart as failed
    log.info("Wesam %s ready at http://%s:%s", __version__, SETTINGS.host, SETTINGS.port)
    yield
    job_manager().shutdown()


app = FastAPI(
    title="Wesam",
    version=__version__,
    description="Local AI video studio. Phase 1: foundation.",
    lifespan=lifespan,
)

app.include_router(system.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")
app.include_router(settings.router, prefix="/api")
app.include_router(editing.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
app.include_router(smart.router, prefix="/api")
app.include_router(captions.router, prefix="/api")
app.include_router(reels.router, prefix="/api")


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail, "status": exc.status_code})


@app.exception_handler(Exception)
async def unhandled_error(_: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled error")
    return JSONResponse(status_code=500, content={"error": f"{type(exc).__name__}: {exc}", "status": 500})


FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard.html")


app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
