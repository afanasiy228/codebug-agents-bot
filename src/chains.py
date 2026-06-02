"""Agent chain orchestration placeholders.

Future chains will allow one agent to ask another agent for a bounded review,
using MAX_CHAIN_DEPTH to avoid uncontrolled recursive delegation.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChainRequest:
    """Description of a future multi-agent handoff."""

    source_agent: str
    target_agent: str
    task: str
    depth: int = 0


def can_delegate(depth: int, max_depth: int) -> bool:
    """Check whether another agent handoff is allowed."""
    return depth < max_depth
