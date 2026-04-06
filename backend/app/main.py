"""Data Engineering Copilot - FastAPI Application."""

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import BASE_DIR, CORS_ORIGINS
from app.database import init_db
from app.routers import analysis, chat, codegen, compare, pipelines

logger = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup and shutdown events."""
    logger.info("Starting Data Engineering Copilot...")
    init_db()
    logger.info("Database initialized.")
    yield
    logger.info("Shutting down Data Engineering Copilot.")


app = FastAPI(
    title="Data Engineering Copilot",
    description=(
        "AI-powered copilot for analyzing, optimizing, and generating "
        "data pipelines. Supports Azure Data Factory, Synapse Analytics, "
        "and Logic Apps."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pipelines.router)
app.include_router(chat.router)
app.include_router(codegen.router)
app.include_router(compare.router)
app.include_router(analysis.router)


@app.get("/api/health")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "service": "Data Engineering Copilot", "version": "1.0.0"}


@app.get("/api/samples/{filename}")
def get_sample(filename: str) -> dict:
    """Serve sample pipeline JSON files."""
    # Sanitize filename to prevent path traversal
    safe_name = Path(filename).name
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    samples_dir = BASE_DIR / "sample_pipelines"
    file_path = (samples_dir / safe_name).resolve()
    if not str(file_path).startswith(str(samples_dir.resolve())):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not file_path.exists() or file_path.suffix != ".json":
        raise HTTPException(status_code=404, detail="Sample not found")
    with open(file_path) as f:
        return json.load(f)
