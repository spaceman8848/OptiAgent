"""FastAPI application entry point for OptiAgent server."""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from server.api.routes import chat, station, report
from server.station_manager.registry import get_registry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("OptiAgent Server starting up...")
    registry = get_registry()
    await registry.start_heartbeat_monitor()
    logger.info("Station heartbeat monitor started")
    yield
    logger.info("OptiAgent Server shutting down...")
    await registry.stop_heartbeat_monitor()


app = FastAPI(
    title="OptiAgent API",
    description="AI-driven optical module testing platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(station.router)
app.include_router(report.router)


@app.get("/")
async def root():
    return {"message": "OptiAgent API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve built UI if available
_ui_dist = os.path.join(os.path.dirname(__file__), "..", "..", "ui", "dist")
if os.path.isdir(_ui_dist):
    app.mount("/app", StaticFiles(directory=_ui_dist, html=True), name="ui")
    logger.info(f"Serving UI from {_ui_dist}")
