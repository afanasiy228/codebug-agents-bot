"""Configuration loading for the future bot service."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    """Environment-driven runtime settings."""

    telegram_bot_token: str
    telegram_allowed_user_ids: str
    memory_repo_url: str
    memory_local_path: str
    codex_command: str
    codex_timeout_seconds: int
    max_chain_depth: int
    history_limit: int


def load_settings() -> Settings:
    """Read settings from environment variables.

    Validation is intentionally lightweight for now. Strong validation and
    secret handling should be added when the runtime integration begins.
    """
    return Settings(
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_allowed_user_ids=os.getenv("TELEGRAM_ALLOWED_USER_IDS", ""),
        memory_repo_url=os.getenv("MEMORY_REPO_URL", ""),
        memory_local_path=os.getenv("MEMORY_LOCAL_PATH", "./memory"),
        codex_command=os.getenv("CODEX_COMMAND", "codex"),
        codex_timeout_seconds=int(os.getenv("CODEX_TIMEOUT_SECONDS", "90")),
        max_chain_depth=int(os.getenv("MAX_CHAIN_DEPTH", "1")),
        history_limit=int(os.getenv("HISTORY_LIMIT", "40")),
    )
