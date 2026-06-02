"""Agent registry for the future CodeBug assistant team."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentProfile:
    """Static description of an agent role."""

    name: str
    role: str
    memory_file: str


AGENTS: tuple[AgentProfile, ...] = (
    AgentProfile("alice-ceo", "Product direction and priorities", "agents/alice-ceo.md"),
    AgentProfile("lisa-designer", "Interface and design quality", "agents/lisa-designer.md"),
    AgentProfile("oleg-marketer", "Positioning and growth", "agents/oleg-marketer.md"),
    AgentProfile(
        "felix-feature-analyst",
        "Feature analysis and user problems",
        "agents/felix-feature-analyst.md",
    ),
    AgentProfile("max-techlead", "Technical architecture and delivery", "agents/max-techlead.md"),
)


def get_agent(name: str) -> AgentProfile | None:
    """Find an agent profile by name."""
    return next((agent for agent in AGENTS if agent.name == name), None)
