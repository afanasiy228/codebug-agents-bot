"""Minimal Telegram bot runtime.

This module implements only service commands. Agents, Obsidian memory, and
Codex CLI integrations are intentionally not connected yet.
"""

from __future__ import annotations

from dotenv import load_dotenv
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

try:
    from .config import Settings, load_settings
except ImportError:  # Allows running this file directly as `python src/bot.py`.
    from config import Settings, load_settings


HELP_TEXT = "\n".join(
    (
        "CodeBug Agents Bot",
        "",
        "Available commands:",
        "/ping - check bot response",
        "/status - check bot status",
        "/help - show this message",
    )
)


async def ping_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /ping."""
    _ = context
    if update.effective_message is not None:
        await update.effective_message.reply_text("pong")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /help."""
    _ = context
    if update.effective_message is not None:
        await update.effective_message.reply_text(HELP_TEXT)


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /status."""
    _ = context
    if update.effective_message is not None:
        await update.effective_message.reply_text("Bot online")


def create_bot(settings: Settings) -> Application:
    """Create a python-telegram-bot application with minimal commands."""
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to start the Telegram bot")

    application = Application.builder().token(settings.telegram_bot_token).build()
    application.add_handler(CommandHandler("ping", ping_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    return application


async def start_bot_polling(application: Application) -> None:
    """Start Telegram polling without blocking the FastAPI event loop."""
    if application.updater is None:
        raise RuntimeError("Telegram application was created without an updater")

    def error_callback(error: TelegramError) -> None:
        application.create_task(application.process_error(error=error, update=None))

    await application.initialize()
    await application.updater.start_polling(
        bootstrap_retries=0,
        drop_pending_updates=False,
        error_callback=error_callback,
    )
    await application.start()


async def stop_bot_polling(application: Application) -> None:
    """Stop Telegram polling and shut down the application cleanly."""
    if application.updater is not None and application.updater.running:
        await application.updater.stop()

    if application.running:
        await application.stop()

    await application.shutdown()


def run_bot() -> None:
    """Load environment settings and start polling."""
    load_dotenv()
    application = create_bot(load_settings())
    application.run_polling()


if __name__ == "__main__":
    run_bot()
