"""FastAPI runtime for the CodeBug Agents Bot service.

This module exposes health/status endpoints and starts the minimal Telegram
bot in the same process when TELEGRAM_BOT_TOKEN is configured. Agents,
Obsidian memory, and Codex CLI integrations are intentionally not connected.
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
import logging

from dotenv import load_dotenv
from fastapi import FastAPI

from .bot import create_bot, start_bot_polling, stop_bot_polling
from .config import load_settings


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start optional Telegram polling alongside the FastAPI service."""
    load_dotenv()
    settings = load_settings()
    telegram_application = None

    if settings.telegram_bot_token:
        telegram_application = create_bot(settings)
        await start_bot_polling(telegram_application)
        logger.info("Telegram bot polling started")
    else:
        logger.info("TELEGRAM_BOT_TOKEN is not set; Telegram bot polling is disabled")

    app.state.telegram_application = telegram_application

    try:
        yield
    finally:
        if telegram_application is not None:
            await stop_bot_polling(telegram_application)
            logger.info("Telegram bot polling stopped")


app = FastAPI(
    title="CodeBug Agents Bot",
    version="0.1.0",
    description="Minimal health server for the future Telegram AI agents bot.",
    lifespan=lifespan,
)


@app.get("/")
def root() -> dict[str, str]:
    """Return basic service availability information."""
    return {"service": "CodeBug Agents Bot", "status": "running"}


@app.get("/health")
def health() -> dict[str, str]:
    """Return a lightweight health check for Render and external pingers."""
    return {"status": "ok"}


@app.get("/status")
def status() -> dict[str, str]:
    """Return basic service metadata."""
    return {"service": "codebug-agents-bot", "status": "ok", "version": "0.1.0"}
