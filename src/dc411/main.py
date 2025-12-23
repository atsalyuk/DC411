"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dc411.api.routes import agencies, chat, health
from dc411.config import get_settings
from dc411.db.session import init_db

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting DC 411...")
    await init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down DC 411...")


app = FastAPI(
    title="DC 411",
    description="Conversational Government Concierge for Washington, DC",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.is_development else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(agencies.router, prefix="/agencies", tags=["Agencies"])
app.include_router(chat.router, prefix="/chat", tags=["Chat"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "DC 411",
        "version": "0.1.0",
        "description": "Conversational Government Concierge for Washington, DC",
        "docs": "/docs",
    }

