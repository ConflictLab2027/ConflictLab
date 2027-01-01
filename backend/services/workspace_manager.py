"""Transactional management of isolated agent workspaces."""

from pathlib import Path

from backend.database import get_connection

from backend.services.repository_database import get_repository

from backend.services.baseline_database import get_baseline

from backend.services.workspace_database import (
    initialize_workspace_database,
    get_agent_workspace,
    insert_agent_workspace
)

from backend.services.agent_workspace_service import (
    create_agent_workspace,
    cleanup_workspace,
    AgentWorkspaceError
)

from backend.services.workspace_paths import validate_agent_workspace

from backend.services.provisioning_lock import PROVISIONING_LOCK, synchronized_provisioning


@synchronized_provisioning
def provision_agent_workspace(project_id, agent_name="agent_a"):
    """Create and persist an isolated agent workspace."""

    if agent_name not in {"agent_a", "agent_b"}:
        raise AgentWorkspaceError("Unsupported agent.")

    agent_label = "Agent A" if agent_name == "agent_a" else "Agent B"

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise AgentWorkspaceError("Project repository not found.")

    repository_id = repository["id"]

    baseline = get_baseline(repository_id)

    if baseline is None:
        raise AgentWorkspaceError("Repository baseline not found.")

    existing = get_agent_workspace(repository_id, agent_name)

    if existing is not None:
        raise AgentWorkspaceError("Agent workspace already exists.")

    workspace = create_agent_workspace(
        repository,
        baseline,
        agent_name
    )

    try:
        with get_connection() as connection:

            insert_agent_workspace(connection, workspace)

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id, action, message, level
                )
                VALUES (?, ?, ?, ?)
            """, (
                project_id,
                "AGENT_WORKSPACE_CREATED",
                f"{agent_label} isolated workspace created.",
                "INFO"
            ))

    except Exception:

        destination = validate_agent_workspace(
            workspace["workspace_path"],
            repository_id,
            agent_name
        )

        cleanup_workspace(destination)

        raise

    return get_agent_workspace(repository_id, agent_name)
