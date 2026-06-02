"""Chat summary generation and storage."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

try:
    from .config import Settings
    from .history import HistoryMessage, count_chat_messages, format_history_line, get_recent_chat_messages
    from .llm import generate_text
    from .memory import get_memory_root, sync_memory
except ImportError:  # Allows direct script-style imports.
    from config import Settings
    from history import HistoryMessage, count_chat_messages, format_history_line, get_recent_chat_messages
    from llm import generate_text
    from memory import get_memory_root, sync_memory


SUMMARY_STATE_PATH = Path("data/summary_state.json")
SUMMARIES_RELATIVE_PATH = Path("chat/summaries.md")


@dataclass(frozen=True)
class SummaryResult:
    """Result of a summary generation attempt."""

    text: str
    path: Path
    used_llm: bool


def maybe_auto_summarize(settings: Settings, chat_id: int | str) -> SummaryResult | None:
    """Summarize after every configured batch of new messages."""
    current_count = count_chat_messages(chat_id)
    state = _read_summary_state()
    last_count = int(state.get(str(chat_id), 0))
    if current_count - last_count < settings.summary_interval:
        return None

    result = summarize_chat(settings, chat_id, limit=settings.summary_interval)
    state[str(chat_id)] = current_count
    _write_summary_state(state)
    return result


def summarize_chat(settings: Settings, chat_id: int | str, limit: int | None = None) -> SummaryResult:
    """Create and append a summary for one chat."""
    messages = get_recent_chat_messages(chat_id, limit or settings.summary_interval)
    summary_text, used_llm = _generate_summary_text(settings, messages)
    path = _summaries_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_append_summary(path, chat_id, summary_text), encoding="utf-8")
    return SummaryResult(text=summary_text, path=path, used_llm=used_llm)


def read_summaries(settings: Settings) -> str:
    """Read accumulated summaries from memory."""
    path = _summaries_path(settings)
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _generate_summary_text(settings: Settings, messages: list[HistoryMessage]) -> tuple[str, bool]:
    if not messages:
        return _fallback_summary(messages), False

    prompt = "\n".join(
        (
            "Сделай краткую рабочую сводку обсуждения CodeBug.",
            "Формат строго:",
            "Обсуждали:",
            "...",
            "Решили:",
            "...",
            "Открытые вопросы:",
            "...",
            "",
            "Сообщения:",
            "\n".join(format_history_line(message) for message in messages),
        )
    )
    result = generate_text(settings, prompt)
    if result.available:
        return result.text, True
    return _fallback_summary(messages), False


def _fallback_summary(messages: list[HistoryMessage]) -> str:
    if not messages:
        return "Обсуждали:\n- Сообщений пока нет.\n\nРешили:\n- Нет решений.\n\nОткрытые вопросы:\n- Нет данных."

    recent = [format_history_line(message) for message in messages[-10:]]
    return "\n".join(
        (
            "Обсуждали:",
            *[f"- {line}" for line in recent],
            "",
            "Решили:",
            "- Явных решений без LLM не выделено.",
            "",
            "Открытые вопросы:",
            "- Нужна ручная проверка обсуждения.",
        )
    )


def _summaries_path(settings: Settings) -> Path:
    if settings.memory_repo_url:
        memory_root = sync_memory(settings)
    else:
        memory_root = get_memory_root(settings.memory_local_path)
    return memory_root / SUMMARIES_RELATIVE_PATH


def _append_summary(path: Path, chat_id: int | str, summary_text: str) -> str:
    previous = path.read_text(encoding="utf-8") if path.exists() else "# Chat Summaries\n"
    timestamp = datetime.now(timezone.utc).isoformat()
    entry = f"\n\n## Chat {chat_id} - {timestamp}\n\n{summary_text.strip()}\n"
    return previous.rstrip() + entry


def _read_summary_state() -> dict[str, int]:
    if not SUMMARY_STATE_PATH.exists():
        return {}
    try:
        return json.loads(SUMMARY_STATE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _write_summary_state(state: dict[str, int]) -> None:
    SUMMARY_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
