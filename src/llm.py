"""LLM adapters for Codex CLI and OpenAI API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
import shlex
import subprocess

try:
    from .config import Settings
except ImportError:  # Allows direct script-style imports.
    from config import Settings


logger = logging.getLogger(__name__)

LLM_UNAVAILABLE_MESSAGE = "Сейчас языковая модель недоступна."
_LAST_SUCCESS_AT: dict[str, str] = {}


@dataclass(frozen=True)
class LLMResult:
    """Result of an LLM generation attempt."""

    text: str
    available: bool
    provider: str
    error: str = ""


@dataclass(frozen=True)
class LLMStatus:
    """Current LLM provider diagnostics."""

    provider: str
    codex_available: bool
    last_success_at: str


class CodexProvider:
    """Codex CLI provider using `codex exec`."""

    def __init__(self, command: str, timeout_seconds: int) -> None:
        self.command = command
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> LLMResult:
        """Run Codex CLI and return the final text."""
        command = self._build_command()
        try:
            result = subprocess.run(
                command,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            logger.warning("Codex request timed out after %s seconds", self.timeout_seconds)
            return LLMResult(
                text="Codex не успел ответить за 60 секунд. Попробуйте повторить запрос короче.",
                available=False,
                provider="codex",
                error=str(error),
            )
        except OSError as error:
            logger.warning("Codex CLI is not available: %s", error)
            return LLMResult(
                text="Codex CLI сейчас недоступен на сервере.",
                available=False,
                provider="codex",
                error=str(error),
            )

        output = (result.stdout or "").strip()
        if result.returncode != 0 or not output:
            error = (result.stderr or f"Codex exited with code {result.returncode}").strip()
            logger.warning("Codex CLI failed: %s", error)
            return LLMResult(
                text="Codex завершился с ошибкой. Подробности записаны в лог.",
                available=False,
                provider="codex",
                error=error,
            )

        _record_success("codex")
        return LLMResult(text=output, available=True, provider="codex")

    def is_available(self) -> bool:
        """Return whether the Codex executable can be invoked."""
        command = shlex.split(self.command)
        if not command:
            return False

        try:
            result = subprocess.run(
                [command[0], "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except OSError:
            return False

        return result.returncode == 0

    def _build_command(self) -> list[str]:
        """Build `codex exec` command and read prompt from stdin."""
        command = shlex.split(self.command)
        if not command:
            raise OSError("CODEX_COMMAND is not configured")

        if len(command) == 1 and command[0] == "codex":
            return ["codex", "exec", "--skip-git-repo-check", "-"]

        if command[:2] == ["codex", "exec"]:
            return [*command, "-"]

        return [*command, "exec", "--skip-git-repo-check", "-"]


def generate_text(settings: Settings, prompt: str) -> LLMResult:
    """Generate text using the configured provider."""
    provider = settings.llm_provider
    if provider == "openai":
        return _generate_openai(settings, prompt)
    if provider == "codex":
        return CodexProvider(settings.codex_command, settings.codex_timeout_seconds).generate(prompt)

    return LLMResult(
        text=LLM_UNAVAILABLE_MESSAGE,
        available=False,
        provider=provider or "none",
        error="LLM_PROVIDER is not configured",
    )


def get_llm_status(settings: Settings) -> LLMStatus:
    """Return provider status for Telegram diagnostics."""
    provider = settings.llm_provider or "none"
    codex_available = CodexProvider(settings.codex_command, settings.codex_timeout_seconds).is_available()
    return LLMStatus(
        provider=provider,
        codex_available=codex_available,
        last_success_at=_LAST_SUCCESS_AT.get(provider, "never"),
    )


def _generate_openai(settings: Settings, prompt: str) -> LLMResult:
    """Generate text via the OpenAI Responses API."""
    if not settings.openai_api_key:
        return LLMResult(
            text=LLM_UNAVAILABLE_MESSAGE,
            available=False,
            provider="openai",
            error="OPENAI_API_KEY is not configured",
        )

    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        response = client.responses.create(model=settings.openai_model, input=prompt)
        text = (response.output_text or "").strip()
        if not text:
            return LLMResult(text=LLM_UNAVAILABLE_MESSAGE, available=False, provider="openai", error="empty output")
        _record_success("openai")
        return LLMResult(text=text, available=True, provider="openai")
    except Exception as error:  # noqa: BLE001 - provider failure should not crash Telegram.
        logger.warning("OpenAI generation failed: %s", error)
        return LLMResult(
            text=LLM_UNAVAILABLE_MESSAGE,
            available=False,
            provider="openai",
            error=str(error),
        )


def _record_success(provider: str) -> None:
    """Remember the latest successful request time for process-local diagnostics."""
    _LAST_SUCCESS_AT[provider] = datetime.now(timezone.utc).isoformat(timespec="seconds")
