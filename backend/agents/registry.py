"""Registry of supported coding agents."""

from backend.agents.base_agent import (
    AgentIdentity,
    CodingAgent,
)


def get_agent(agent_name: str) -> CodingAgent:
    return CodingAgent(AgentIdentity(agent_name))


def list_agents() -> tuple[CodingAgent, ...]:
    return tuple(
        CodingAgent(identity)
        for identity in AgentIdentity
    )
