"""Small shared helpers for the future bot."""


def normalize_message_text(text: str) -> str:
    """Normalize incoming message text before routing."""
    return text.strip()


def is_chat_allowed(chat_id: str, allowed_chat_id: str) -> bool:
    """Check whether a Telegram chat is allowed to use the bot."""
    return bool(allowed_chat_id) and chat_id == allowed_chat_id
