"""Project memory access placeholders.

The future implementation will clone or update the separate memory repository,
read markdown context files, and write approved summaries back to git.
"""

from pathlib import Path


def get_memory_root(memory_local_path: str) -> Path:
    """Return the configured local memory repository path."""
    return Path(memory_local_path)


def read_memory_file(memory_root: Path, relative_path: str) -> str:
    """Read a memory file when integration is implemented.

    For now this returns an empty string instead of touching disk. The function
    marks the intended API boundary for memory access.
    """
    _ = memory_root
    _ = relative_path
    return ""
