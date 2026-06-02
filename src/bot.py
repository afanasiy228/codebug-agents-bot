"""Telegram bot construction layer.

This module will eventually own aiogram/python-telegram-bot setup,
middlewares, command registration, and lifecycle hooks.
"""

from dataclasses import dataclass

from config import Settings


@dataclass(frozen=True)
class BotRuntime:
    """Placeholder object describing the prepared bot runtime."""

    settings: Settings


def create_bot(settings: Settings) -> BotRuntime:
    """Create a future Telegram bot runtime.

    The actual Telegram client is not initialized yet because the current
    milestone is project architecture only.
    """
    return BotRuntime(settings=settings)
