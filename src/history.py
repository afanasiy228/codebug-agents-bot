"""Conversation history placeholders."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryMessage:
    """Single message stored in future chat history."""

    role: str
    content: str


def trim_history(messages: list[HistoryMessage], limit: int) -> list[HistoryMessage]:
    """Keep only the most recent messages within the configured limit."""
    if limit <= 0:
        return []
    return messages[-limit:]
