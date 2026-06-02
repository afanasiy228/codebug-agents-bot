"""JSONL-backed Telegram chat history storage."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path


DEFAULT_HISTORY_PATH = Path("data/history.jsonl")


@dataclass(frozen=True)
class HistoryMessage:
    """Single Telegram text message stored for agent context."""

    timestamp: str
    chat_id: str
    user_id: str
    username: str
    first_name: str
    message_text: str


def append_history_message(
    *,
    chat_id: int | str,
    user_id: int | str,
    username: str,
    first_name: str,
    message_text: str,
    history_path: Path = DEFAULT_HISTORY_PATH,
) -> HistoryMessage:
    """Append one Telegram text message to JSONL history."""
    message = HistoryMessage(
        timestamp=datetime.now(timezone.utc).isoformat(),
        chat_id=str(chat_id),
        user_id=str(user_id),
        username=username,
        first_name=first_name,
        message_text=message_text,
    )

    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(asdict(message), ensure_ascii=False) + "\n")

    return message


def get_recent_chat_messages(
    chat_id: int | str,
    limit: int,
    history_path: Path = DEFAULT_HISTORY_PATH,
) -> list[HistoryMessage]:
    """Return the most recent messages for a Telegram chat."""
    if limit <= 0 or not history_path.exists():
        return []

    target_chat_id = str(chat_id)
    messages: list[HistoryMessage] = []

    with history_path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            try:
                payload = json.loads(line)
                message = HistoryMessage(**payload)
            except (TypeError, json.JSONDecodeError):
                continue

            if message.chat_id == target_chat_id:
                messages.append(message)

    return messages[-limit:]


def format_history_line(message: HistoryMessage) -> str:
    """Format one history message for Telegram output."""
    timestamp = _format_time(message.timestamp)
    author = message.username or message.first_name or message.user_id
    text = message.message_text.replace("\n", " ").strip()
    return f"[{timestamp}] {author}: {text}"


def trim_history(messages: list[HistoryMessage], limit: int) -> list[HistoryMessage]:
    """Keep only the most recent messages within the configured limit."""
    if limit <= 0:
        return []
    return messages[-limit:]


def _format_time(timestamp: str) -> str:
    """Format ISO timestamp as HH:MM."""
    try:
        return datetime.fromisoformat(timestamp).strftime("%H:%M")
    except ValueError:
        return "--:--"
