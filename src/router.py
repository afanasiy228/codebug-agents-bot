"""Message routing placeholders.

Future routing will convert Telegram updates into agent tasks and decide
which agent or chain should handle each message.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteResult:
    """Result of choosing a handler for an incoming message."""

    agent_name: str
    reason: str


def route_message(message_text: str) -> RouteResult:
    """Return a placeholder route for a message.

    Real routing rules and intent detection are intentionally deferred.
    """
    _ = message_text
    return RouteResult(agent_name="alice-ceo", reason="default scaffold route")
