"""Reusable coding agent architecture."""

from dataclasses import dataclass
from enum import Enum


class AgentIdentity(str, Enum):
    AGENT_A = "agent_a"
    AGENT_B = "agent_b"


@dataclass(frozen=True, slots=True)
class CodingAgent:
    """Independent coding agent identity."""

    identity: AgentIdentity

    def __post_init__(self):
        if not isinstance(self.identity, AgentIdentity):
            raise ValueError("Invalid agent identity.")

    @property
    def name(self) -> str:
        return self.identity.value

    @property
    def display_name(self) -> str:
        return {
            AgentIdentity.AGENT_A: "Agent A",
            AgentIdentity.AGENT_B: "Agent B",
        }[self.identity]
