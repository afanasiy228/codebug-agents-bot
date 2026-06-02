"""Agent role registry and routing helpers."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class AgentProfile:
    """Static description of an agent role and its memory scope."""

    key: str
    display_name: str
    role: str
    aliases: tuple[str, ...]
    memory_files: tuple[str, ...]


AGENTS: tuple[AgentProfile, ...] = (
    AgentProfile(
        key="ceo",
        display_name="Алиса",
        role="CEO",
        aliases=("алиса", "alice", "ceo"),
        memory_files=(
            "project/overview.md",
            "project/current-priorities.md",
            "project/roadmap.md",
            "project/decisions.md",
            "agents/alice-ceo.md",
        ),
    ),
    AgentProfile(
        key="designer",
        display_name="Лиза",
        role="Designer",
        aliases=("лиза", "lisa", "designer"),
        memory_files=(
            "project/overview.md",
            "design/design-system.md",
            "design/ui-notes.md",
            "design/references.md",
            "agents/lisa-designer.md",
        ),
    ),
    AgentProfile(
        key="marketer",
        display_name="Олег",
        role="Marketer",
        aliases=("олег", "oleg", "marketer"),
        memory_files=(
            "project/overview.md",
            "marketing/positioning.md",
            "marketing/post-ideas.md",
            "marketing/channels.md",
            "product/audience.md",
            "agents/oleg-marketer.md",
        ),
    ),
    AgentProfile(
        key="feature",
        display_name="Феликс",
        role="Feature Analyst",
        aliases=("феликс", "felix", "feature"),
        memory_files=(
            "project/overview.md",
            "product/features.md",
            "product/problems.md",
            "project/current-priorities.md",
            "agents/felix-feature-analyst.md",
        ),
    ),
    AgentProfile(
        key="techlead",
        display_name="Макс",
        role="Techlead",
        aliases=("макс", "max", "techlead"),
        memory_files=(
            "project/overview.md",
            "tech/infrastructure.md",
            "tech/agents-system.md",
            "product/features.md",
            "agents/max-techlead.md",
        ),
    ),
)


def get_agent(key: str) -> AgentProfile | None:
    """Find an agent profile by key."""
    return next((agent for agent in AGENTS if agent.key == key), None)


def route_agent_message(message_text: str) -> tuple[AgentProfile, str] | None:
    """Route a text message when it starts with a known agent name."""
    text = message_text.strip()
    if not text:
        return None

    for agent in AGENTS:
        for alias in sorted(agent.aliases, key=len, reverse=True):
            pattern = rf"^\s*{re.escape(alias)}(?=$|[\s,.:;!?-])"
            match = re.match(pattern, text, flags=re.IGNORECASE)
            if match:
                question = text[match.end() :].lstrip(" \t,.:;!?-")
                return agent, question

    return None
