"""JSONL-backed Telegram chat history storage grouped by chat id."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re


DEFAULT_HISTORY_DIR = Path("data/history")


@dataclass(frozen=True)
class HistoryMessage:
    """Single Telegram text message stored for agent context."""

    timestamp: str
    chat_id: str
    user_id: str
    username: str
    first_name: str
    message_text: str


@dataclass(frozen=True)
class HistoryStats:
    """Aggregate history diagnostics."""

    chat_count: int
    message_count: int
    size_bytes: int


def append_history_message(
    *,
    chat_id: int | str,
    user_id: int | str,
    username: str,
    first_name: str,
    message_text: str,
    history_dir: Path = DEFAULT_HISTORY_DIR,
) -> HistoryMessage | None:
    """Append one Telegram text message to the per-chat JSONL history."""
    clean_text = message_text.strip()
    if not clean_text or clean_text.startswith("/"):
        return None

    message = HistoryMessage(
        timestamp=datetime.now(timezone.utc).isoformat(),
        chat_id=str(chat_id),
        user_id=str(user_id),
        username=username,
        first_name=first_name,
        message_text=clean_text,
    )

    history_dir.mkdir(parents=True, exist_ok=True)
    with _chat_history_path(chat_id, history_dir).open("a", encoding="utf-8") as file:
        file.write(json.dumps(asdict(message), ensure_ascii=False) + "\n")

    return message


def get_recent_chat_messages(
    chat_id: int | str,
    limit: int,
    history_dir: Path = DEFAULT_HISTORY_DIR,
) -> list[HistoryMessage]:
    """Return the most recent messages for a Telegram chat."""
    if limit <= 0:
        return []

    path = _chat_history_path(chat_id, history_dir)
    if not path.exists():
        return []

    return _read_chat_history(path)[-limit:]


def count_chat_messages(chat_id: int | str, history_dir: Path = DEFAULT_HISTORY_DIR) -> int:
    """Return stored message count for one chat."""
    path = _chat_history_path(chat_id, history_dir)
    if not path.exists():
        return 0
    return sum(1 for _ in path.open("r", encoding="utf-8"))


def get_history_stats(history_dir: Path = DEFAULT_HISTORY_DIR) -> HistoryStats:
    """Return aggregate stats for all stored chat histories."""
    if not history_dir.exists():
        return HistoryStats(chat_count=0, message_count=0, size_bytes=0)

    files = list(history_dir.glob("*.jsonl"))
    return HistoryStats(
        chat_count=len(files),
        message_count=sum(sum(1 for _ in file.open("r", encoding="utf-8")) for file in files),
        size_bytes=sum(file.stat().st_size for file in files),
    )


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


def _read_chat_history(path: Path) -> list[HistoryMessage]:
    """Read one chat JSONL file."""
    messages: list[HistoryMessage] = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
                messages.append(HistoryMessage(**payload))
            except (TypeError, json.JSONDecodeError):
                continue
    return messages


def _chat_history_path(chat_id: int | str, history_dir: Path) -> Path:
    """Return a safe per-chat JSONL path."""
    safe_chat_id = re.sub(r"[^0-9A-Za-z_-]", "_", str(chat_id))
    return history_dir / f"{safe_chat_id}.jsonl"


def _format_time(timestamp: str) -> str:
    """Format ISO timestamp as HH:MM."""
    try:
        return datetime.fromisoformat(timestamp).strftime("%H:%M")
    except ValueError:
        return "--:--"
