"""Application entry point for the future CodeBug Telegram AI agents bot."""

from bot import create_bot
from config import load_settings


def main() -> None:
    """Load configuration and prepare the bot runtime.

    Telegram polling/webhook startup is intentionally not implemented yet.
    This file only defines the place where the production bootstrap will live.
    """
    settings = load_settings()
    bot = create_bot(settings)

    # Future step: start Telegram polling or webhook handling here.
    # Keeping the variables referenced makes the scaffold explicit.
    _ = bot


if __name__ == "__main__":
    main()
