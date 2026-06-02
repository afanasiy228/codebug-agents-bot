"""Codex CLI execution placeholder.

This boundary will eventually run Codex CLI with prompts assembled from the
selected agent, memory files, and recent Telegram history.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CodexResult:
    """Result returned by a future Codex CLI invocation."""

    output: str
    exit_code: int


def run_codex(prompt: str, command: str, timeout_seconds: int) -> CodexResult:
    """Return a placeholder Codex result.

    No subprocess is started in the scaffold stage.
    """
    _ = prompt
    _ = command
    _ = timeout_seconds
    return CodexResult(output="", exit_code=0)
