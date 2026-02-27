"""
AcceleratorBot – Application Entry Point
Initializes FastAPI, mounts static frontend, registers API routers,
and triggers knowledge base ingestion on startup.
"""

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.api.routes import chat, upload
from app.services.ingestion import IngestionService

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s %(name)s – %(message)s",
)
logger = logging.getLogger("slearnt")


# ---------------------------------------------------------------------------
# Lifespan: startup / shutdown events
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run knowledge base ingestion once on server startup."""
    logger.info("Starting AcceleratorBot …")
    ingestion = IngestionService()
    ingestion.ingest()
    logger.info("Knowledge base ready. Server is live.")
    yield
    logger.info("AcceleratorBot shutting down.")


# ---------------------------------------------------------------------------
# FastAPI application instance
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="RAG-based chatbot for startup accelerator applications.",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------
app.include_router(chat.router, prefix="/api")
app.include_router(upload.router, prefix="/api")

# ---------------------------------------------------------------------------
# Serve frontend static files
# ---------------------------------------------------------------------------
app.mount(
    "/static",
    StaticFiles(directory=settings.frontend_dir),
    name="static",
)


@app.get("/", include_in_schema=False)
async def serve_index():
    """Serve the main frontend page."""
    return FileResponse(f"{settings.frontend_dir}/index.html")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )
