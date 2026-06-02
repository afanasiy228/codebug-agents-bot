"""Minimal Telegram bot runtime.

This module implements only service commands. Agents, Obsidian memory, and
Codex CLI integrations are intentionally not connected yet.
"""

from __future__ import annotations

import asyncio
import logging

from dotenv import load_dotenv
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

try:
    from .agents import AGENTS, AgentProfile, build_agent_behavior_prompt, route_agent_message
    from .config import Settings, load_settings
    from .history import (
        append_history_message,
        format_history_line,
        get_history_stats,
        get_recent_chat_messages,
    )
    from .llm import generate_text, get_llm_status
    from .memory import get_memory_status, load_memory_context
    from .summaries import maybe_auto_summarize, read_summaries, summarize_chat
except ImportError:  # Allows running this file directly as `python src/bot.py`.
    from agents import AGENTS, AgentProfile, build_agent_behavior_prompt, route_agent_message
    from config import Settings, load_settings
    from history import append_history_message, format_history_line, get_history_stats, get_recent_chat_messages
    from llm import generate_text, get_llm_status
    from memory import get_memory_status, load_memory_context
    from summaries import maybe_auto_summarize, read_summaries, summarize_chat


logger = logging.getLogger(__name__)


HELP_TEXT = "\n".join(
    (
        "CodeBug Agents Bot",
        "",
        "Available commands:",
        "/ping - check bot response",
        "/status - check bot status",
        "/memory - show memory repository status",
        "/history - show recent chat messages",
        "/historystats - show history storage stats",
        "/summarize - summarize current chat",
        "/llmtest - test configured LLM",
        "/llmstatus - show LLM status",
        "/agents - show agent roles",
        "/myid - show your Telegram user id",
        "/chatid - show current chat id",
        "/help - show this message",
        "",
        "Agent examples:",
        "Алиса, что делать дальше?",
        "Лиза оцени дизайн",
        "Олег придумай пост",
        "Феликс стоит ли делать рейтинг?",
        "Макс насколько сложно это реализовать?",
    )
)


async def ping_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /ping."""
    if _is_user_allowed(update, context) and update.effective_message is not None:
        await update.effective_message.reply_text("pong")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /help."""
    if _is_user_allowed(update, context) and update.effective_message is not None:
        await update.effective_message.reply_text(HELP_TEXT)


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /status."""
    if _is_user_allowed(update, context) and update.effective_message is not None:
        await update.effective_message.reply_text("Bot online")


async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply with the Telegram user id."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    user = update.effective_user
    if user is not None:
        await update.effective_message.reply_text(f"User ID: {user.id}")


async def chatid_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply with the Telegram chat id."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    chat = update.effective_chat
    if chat is not None:
        await update.effective_message.reply_text(f"Chat ID: {chat.id}")


async def memory_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply with memory repository diagnostics."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    settings = _get_settings(context)
    try:
        status = await asyncio.to_thread(get_memory_status, settings)
    except Exception as error:  # noqa: BLE001 - diagnostics command should not crash the bot.
        logger.warning("Failed to load memory status: %s", error)
        await update.effective_message.reply_text(f"Memory error: {error}")
        return

    found_files = "\n".join(f"- {path}" for path in status.found_files[:20])
    if not found_files:
        found_files = "- files not found"

    await update.effective_message.reply_text(
        "\n".join(
            (
                "Memory status",
                f"MEMORY_REPO_URL: {status.repo_url or 'not set'}",
                f"MEMORY_LOCAL_PATH: {status.local_path}",
                f"Folder available: {'yes' if status.is_available else 'no'}",
                f"Loaded context size: ~{status.total_chars} chars",
                "Found core files:",
                found_files,
            )
        )
    )


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show recent chat history for the current chat."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    chat = update.effective_chat
    if chat is None:
        return

    history = await asyncio.to_thread(get_recent_chat_messages, chat.id, 10)
    if not history:
        await update.effective_message.reply_text("История пока пустая.")
        return

    await update.effective_message.reply_text("\n".join(format_history_line(message) for message in history))


async def historystats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show aggregate history diagnostics."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    stats = await asyncio.to_thread(get_history_stats)
    await update.effective_message.reply_text(
        "\n".join(
            (
                "History stats",
                f"Chats: {stats.chat_count}",
                f"Messages: {stats.message_count}",
                f"Size: {stats.size_bytes} bytes",
            )
        )
    )


async def summarize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Manually summarize the current chat."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    chat = update.effective_chat
    if chat is None:
        return

    settings = _get_settings(context)
    try:
        result = await asyncio.to_thread(summarize_chat, settings, chat.id)
    except Exception as error:  # noqa: BLE001 - diagnostics command should not crash the bot.
        logger.warning("Failed to summarize chat: %s", error)
        await update.effective_message.reply_text(f"Не удалось создать сводку: {error}")
        return

    prefix = "Сводка обновлена." if result.used_llm else "Сводка обновлена без LLM."
    await update.effective_message.reply_text(f"{prefix}\n\n{result.text}")


async def llmtest_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Run a minimal LLM test request."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    settings = _get_settings(context)
    result = await asyncio.to_thread(generate_text, settings, "Ответь одним словом: работает")
    await update.effective_message.reply_text(result.text)


async def llmstatus_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show configured LLM provider status."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    settings = _get_settings(context)
    status = await asyncio.to_thread(get_llm_status, settings)
    await update.effective_message.reply_text(
        "\n".join(
            (
                "LLM status",
                f"Provider: {status.provider}",
                f"Codex available: {'yes' if status.codex_available else 'no'}",
                f"Last successful request: {status.last_success_at}",
            )
        )
    )


async def agents_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show available agents and their roles."""
    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    lines = ["Агенты CodeBug:"]
    for agent in AGENTS:
        aliases = ", ".join(agent.aliases)
        lines.append(f"- {agent.display_name} / {agent.role} ({agent.key}) - aliases: {aliases}")

    await update.effective_message.reply_text("\n".join(lines))


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Store ordinary text messages and route agent-addressed messages."""
    await _save_text_history(update, context)

    if not _is_user_allowed(update, context) or update.effective_message is None:
        return

    message_text = update.effective_message.text or ""
    routed = route_agent_message(message_text)
    if routed is None:
        return

    agent, user_question = routed
    settings = _get_settings(context)
    chat = update.effective_chat
    history = []
    if chat is not None:
        history = await asyncio.to_thread(get_recent_chat_messages, chat.id, settings.history_limit)

    try:
        memory_context = await asyncio.to_thread(load_memory_context, settings, agent.memory_files)
    except Exception as error:  # noqa: BLE001 - keep bot responsive if memory sync fails.
        logger.warning("Failed to load memory for agent %s: %s", agent.key, error)
        await update.effective_message.reply_text(f"{agent.display_name}: не удалось загрузить память: {error}")
        return

    summaries = await asyncio.to_thread(read_summaries, settings)
    chain_note = await _build_chain_note(
        source_agent=agent,
        user_question=user_question,
        settings=settings,
        summaries=summaries,
        history=history,
    )
    prompt_history = history
    if chain_note:
        prompt_history = [*history, _chain_note_to_history_message(chain_note)]

    prompt = _build_agent_prompt(
        agent=agent,
        user_question=user_question,
        memory_context=memory_context,
        summaries=summaries,
        history=prompt_history,
        depth=0,
        settings=settings,
    )
    result = await asyncio.to_thread(generate_text, settings, prompt)
    await update.effective_message.reply_text(result.text)


def create_bot(settings: Settings) -> Application:
    """Create a python-telegram-bot application with minimal commands."""
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to start the Telegram bot")

    if not _parse_allowed_user_ids(settings.telegram_allowed_user_ids):
        logger.warning("TELEGRAM_ALLOWED_USER_IDS is not set; dev mode is enabled and bot will answer all users")

    application = Application.builder().token(settings.telegram_bot_token).build()
    application.bot_data["settings"] = settings
    application.add_handler(CommandHandler("ping", ping_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("myid", myid_command))
    application.add_handler(CommandHandler("chatid", chatid_command))
    application.add_handler(CommandHandler("memory", memory_command))
    application.add_handler(CommandHandler("history", history_command))
    application.add_handler(CommandHandler("historystats", historystats_command))
    application.add_handler(CommandHandler("summarize", summarize_command))
    application.add_handler(CommandHandler("llmtest", llmtest_command))
    application.add_handler(CommandHandler("llmstatus", llmstatus_command))
    application.add_handler(CommandHandler("agents", agents_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    return application


async def start_bot_polling(application: Application) -> None:
    """Start Telegram polling without blocking the FastAPI event loop."""
    if application.updater is None:
        raise RuntimeError("Telegram application was created without an updater")

    def error_callback(error: TelegramError) -> None:
        application.create_task(application.process_error(error=error, update=None))

    await application.initialize()
    await application.updater.start_polling(
        bootstrap_retries=0,
        drop_pending_updates=False,
        error_callback=error_callback,
    )
    await application.start()


async def stop_bot_polling(application: Application) -> None:
    """Stop Telegram polling and shut down the application cleanly."""
    if application.updater is not None and application.updater.running:
        await application.updater.stop()

    if application.running:
        await application.stop()

    await application.shutdown()


def run_bot() -> None:
    """Load environment settings and start polling."""
    load_dotenv()
    application = create_bot(load_settings())
    application.run_polling()


def _get_settings(context: ContextTypes.DEFAULT_TYPE) -> Settings:
    """Return runtime settings stored on the Telegram application."""
    settings = context.application.bot_data.get("settings")
    if not isinstance(settings, Settings):
        raise RuntimeError("Bot settings are not configured")
    return settings


def _is_user_allowed(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check TELEGRAM_ALLOWED_USER_IDS, if configured."""
    settings = _get_settings(context)
    allowed_user_ids = _parse_allowed_user_ids(settings.telegram_allowed_user_ids)
    if not allowed_user_ids:
        return True

    user = update.effective_user
    return user is not None and str(user.id) in allowed_user_ids


def _parse_allowed_user_ids(raw_value: str) -> set[str]:
    """Parse comma-separated Telegram user ids from env."""
    return {item.strip() for item in raw_value.split(",") if item.strip()}


async def _save_text_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Persist a Telegram text message if it has chat, user, and text."""
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    if message is None or chat is None or user is None or not message.text:
        return

    saved = await asyncio.to_thread(
        append_history_message,
        chat_id=chat.id,
        user_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        message_text=message.text,
    )
    if saved is None:
        return

    settings = _get_settings(context)
    try:
        await asyncio.to_thread(maybe_auto_summarize, settings, chat.id)
    except Exception as error:  # noqa: BLE001 - summary failures should not affect chat handling.
        logger.warning("Auto summary failed: %s", error)


def _build_agent_prompt(
    *,
    agent: AgentProfile,
    user_question: str,
    memory_context,
    summaries: str,
    history,
    depth: int,
    settings: Settings,
) -> str:
    """Build private LLM context for an agent response."""
    _ = depth
    _ = settings
    memory_text = "\n\n".join(f"# {path}\n{content}" for path, content in memory_context.files.items())
    history_text = "\n".join(format_history_line(message) for message in history)
    question = user_question or "(пустой вопрос)"

    return "\n\n".join(
        (
            "Роль агента:",
            build_agent_behavior_prompt(agent),
            "Память агента:",
            memory_text or "Память недоступна.",
            "Сводки чата:",
            summaries or "Сводок пока нет.",
            "История:",
            history_text or "История пока пустая.",
            "Вопрос:",
            question,
        )
    )


async def _build_chain_note(
    *,
    source_agent: AgentProfile,
    user_question: str,
    settings: Settings,
    summaries: str,
    history,
) -> str:
    """Request one bounded supporting opinion from another agent when useful."""
    if settings.max_chain_depth <= 0:
        return ""

    target_agent = _select_chain_agent(source_agent, user_question)
    if target_agent is None:
        return ""

    try:
        target_memory = await asyncio.to_thread(load_memory_context, settings, target_agent.memory_files)
    except Exception as error:  # noqa: BLE001 - chain opinion is optional.
        logger.warning("Failed to load memory for chain agent %s: %s", target_agent.key, error)
        return ""

    prompt = _build_agent_prompt(
        agent=target_agent,
        user_question=user_question,
        memory_context=target_memory,
        summaries=summaries,
        history=history,
        depth=1,
        settings=settings,
    )
    result = await asyncio.to_thread(generate_text, settings, prompt)
    if not result.available:
        return ""

    return f"{target_agent.display_name} / {target_agent.role}: {result.text}"


def _select_chain_agent(source_agent: AgentProfile, user_question: str) -> AgentProfile | None:
    """Select one useful second opinion with a conservative heuristic."""
    text = user_question.lower()
    candidates = (
        (("рейтинг", "достижен", "фич", "mvp", "приоритет"), "feature"),
        (("дизайн", "ui", "интерфейс", "экран"), "designer"),
        (("пост", "маркет", "запуск", "канал"), "marketer"),
        (("сложно", "реализ", "архитект", "баг", "код"), "techlead"),
    )
    for keywords, agent_key in candidates:
        if source_agent.key != agent_key and any(keyword in text for keyword in keywords):
            return next((agent for agent in AGENTS if agent.key == agent_key), None)
    return None


def _chain_note_to_history_message(chain_note: str):
    """Represent one supporting agent opinion as history-like context."""
    from datetime import datetime, timezone

    try:
        from .history import HistoryMessage
    except ImportError:
        from history import HistoryMessage

    return HistoryMessage(
        timestamp=datetime.now(timezone.utc).isoformat(),
        chat_id="agent-chain",
        user_id="agent",
        username="agent-chain",
        first_name="Agent",
        message_text=chain_note,
    )

# Backward-compatible alias for local handler tests.
agent_message = text_message


if __name__ == "__main__":
    run_bot()
