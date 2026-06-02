"""LLM adapters for Codex CLI and OpenAI API."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import shlex
import subprocess

try:
    from .config import Settings
except ImportError:  # Allows direct script-style imports.
    from config import Settings


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMResult:
    """Result of an LLM generation attempt."""

    text: str
    available: bool
    provider: str
    error: str = ""


def generate_text(settings: Settings, prompt: str) -> LLMResult:
    """Generate text using the configured provider."""
    provider = settings.llm_provider
    if provider == "openai":
        return _generate_openai(settings, prompt)
    if provider == "codex":
        return _generate_codex(settings, prompt)

    return LLMResult(
        text="Сейчас языковая модель недоступна.",
        available=False,
        provider=provider or "none",
        error="LLM_PROVIDER is not configured",
    )


def _generate_openai(settings: Settings, prompt: str) -> LLMResult:
    """Generate text via the OpenAI Responses API."""
    if not settings.openai_api_key:
        return LLMResult(
            text="Сейчас языковая модель недоступна.",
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
            text = "Сейчас языковая модель недоступна."
        return LLMResult(text=text, available=bool(response.output_text), provider="openai")
    except Exception as error:  # noqa: BLE001 - provider failure should not crash Telegram.
        logger.warning("OpenAI generation failed: %s", error)
        return LLMResult(
            text="Сейчас языковая модель недоступна.",
            available=False,
            provider="openai",
            error=str(error),
        )


def _generate_codex(settings: Settings, prompt: str) -> LLMResult:
    """Generate text via Codex CLI subprocess."""
    command = shlex.split(settings.codex_command)
    if not command:
        return LLMResult(
            text="Сейчас языковая модель недоступна.",
            available=False,
            provider="codex",
            error="CODEX_COMMAND is not configured",
        )

    if len(command) == 1 and command[0] == "codex":
        command = ["codex", "exec", "--skip-git-repo-check", prompt]

    try:
        result = subprocess.run(
            command,
            input=prompt,
            capture_output=True,
            text=True,
            timeout=settings.codex_timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        logger.warning("Codex generation failed: %s", error)
        return LLMResult(
            text="Сейчас языковая модель недоступна.",
            available=False,
            provider="codex",
            error=str(error),
        )

    output = (result.stdout or "").strip()
    if result.returncode != 0 or not output:
        error = (result.stderr or f"Codex exited with code {result.returncode}").strip()
        logger.warning("Codex generation failed: %s", error)
        return LLMResult(
            text="Сейчас языковая модель недоступна.",
            available=False,
            provider="codex",
            error=error,
        )

    return LLMResult(text=output, available=True, provider="codex")
