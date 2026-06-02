"""Read markdown memory from the external CodeBug memory repository."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import subprocess

try:
    from .config import Settings
except ImportError:  # Allows direct script-style imports.
    from config import Settings


logger = logging.getLogger(__name__)

CORE_MEMORY_FILES: tuple[str, ...] = (
    "project/overview.md",
    "project/current-priorities.md",
    "project/roadmap.md",
    "project/decisions.md",
    "product/features.md",
    "product/audience.md",
    "design/design-system.md",
    "marketing/positioning.md",
    "agents/alice-ceo.md",
    "agents/lisa-designer.md",
    "agents/oleg-marketer.md",
    "agents/felix-feature-analyst.md",
    "agents/max-techlead.md",
)


@dataclass(frozen=True)
class MemoryContext:
    """Loaded markdown context for a single agent request."""

    files: dict[str, str]
    missing_files: tuple[str, ...]
    local_path: Path

    @property
    def total_chars(self) -> int:
        """Return approximate context size in characters."""
        return sum(len(content) for content in self.files.values())


@dataclass(frozen=True)
class MemoryStatus:
    """Diagnostics shown by the /memory command."""

    repo_url: str
    local_path: Path
    is_available: bool
    found_files: tuple[str, ...]
    total_chars: int


def get_memory_root(memory_local_path: str) -> Path:
    """Return the configured local memory repository path."""
    return Path(memory_local_path).expanduser()


def sync_memory(settings: Settings) -> Path:
    """Clone or pull the memory repository if MEMORY_REPO_URL is configured."""
    memory_root = get_memory_root(settings.memory_local_path)

    if not settings.memory_repo_url:
        logger.warning("MEMORY_REPO_URL is not set; memory sync is disabled")
        return memory_root

    if not memory_root.exists():
        logger.info("Cloning memory repository into %s", memory_root)
        memory_root.parent.mkdir(parents=True, exist_ok=True)
        _run_git(("git", "clone", settings.memory_repo_url, str(memory_root)))
        return memory_root

    if (memory_root / ".git").exists():
        logger.info("Pulling latest memory repository changes from %s", memory_root)
        _run_git(("git", "-C", str(memory_root), "pull", "--ff-only"))
    else:
        logger.warning("MEMORY_LOCAL_PATH exists but is not a git repository: %s", memory_root)

    return memory_root


def load_memory_context(settings: Settings, relative_paths: tuple[str, ...]) -> MemoryContext:
    """Sync memory and read selected markdown files."""
    memory_root = sync_memory(settings)
    files: dict[str, str] = {}
    missing_files: list[str] = []

    for relative_path in relative_paths:
        file_path = memory_root / relative_path
        if not file_path.exists():
            logger.warning("Memory file is missing: %s", file_path)
            missing_files.append(relative_path)
            continue

        files[relative_path] = file_path.read_text(encoding="utf-8")

    return MemoryContext(files=files, missing_files=tuple(missing_files), local_path=memory_root)


def get_memory_status(settings: Settings) -> MemoryStatus:
    """Return memory repository diagnostics for the /memory command."""
    memory_root = sync_memory(settings)
    found_files: list[str] = []
    total_chars = 0

    for relative_path in CORE_MEMORY_FILES:
        file_path = memory_root / relative_path
        if file_path.exists():
            found_files.append(relative_path)
            total_chars += len(file_path.read_text(encoding="utf-8"))

    return MemoryStatus(
        repo_url=settings.memory_repo_url,
        local_path=memory_root,
        is_available=memory_root.exists(),
        found_files=tuple(found_files),
        total_chars=total_chars,
    )


def build_context_summary(context: MemoryContext) -> list[str]:
    """Build a short deterministic summary from loaded markdown files."""
    joined = "\n".join(context.files.values()).lower()
    bullets: list[str] = []

    if "тренаж" in joined and "ошиб" in joined:
        bullets.append("CodeBug - тренажер по поиску ошибок в коде")

    if "сет задач" in joined or "тестирование" in joined or "запуск" in joined:
        bullets.append("Текущие приоритеты: сет задач, тестирование платформы, запуск")

    if not bullets:
        for content in context.files.values():
            for line in content.splitlines():
                clean_line = line.strip(" #-")
                if clean_line:
                    bullets.append(clean_line)
                    break
            if bullets:
                break

    return bullets[:3]


def _run_git(command: tuple[str, ...]) -> None:
    """Run a git command and log failures without exposing secrets."""
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        logger.warning("Git command failed: %s", error.stderr.strip() or error)
        raise
