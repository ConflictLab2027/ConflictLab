"""Persistent agent workspace metadata."""

from backend.database import get_connection
from backend.services.baseline_database import initialize_baseline_database

from backend.services.provisioning_lock import PROVISIONING_LOCK, synchronized_provisioning


def initialize_workspace_database():
    """Initialize agent workspace storage."""

    initialize_baseline_database()

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_workspaces (
                id TEXT PRIMARY KEY,
                repository_id TEXT NOT NULL,
                agent_name TEXT NOT NULL
                    CHECK(agent_name IN ('agent_a', 'agent_b')),
                workspace_path TEXT NOT NULL UNIQUE,
                baseline_commit TEXT NOT NULL,
                baseline_hash TEXT NOT NULL,
                branch_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'ready',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(repository_id, agent_name),

                FOREIGN KEY (repository_id)
                    REFERENCES repositories(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_workspaces_repository
            ON agent_workspaces(repository_id)
        """)


def get_agent_workspace(repository_id, agent_name):
    """Retrieve an individual agent workspace."""

    with get_connection() as connection:
        row = connection.execute("""
            SELECT *
            FROM agent_workspaces
            WHERE repository_id = ?
            AND agent_name = ?
        """, (repository_id, agent_name)).fetchone()

        return dict(row) if row else None


def list_agent_workspaces(repository_id):
    """Retrieve all workspaces belonging to a repository."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM agent_workspaces
            WHERE repository_id = ?
            ORDER BY agent_name
        """, (repository_id,)).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":
    initialize_workspace_database()

    with get_connection() as connection:
        table = connection.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table'
            AND name = 'agent_workspaces'
        """).fetchone()

        assert table is not None

        index = connection.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'index'
            AND name = 'idx_workspaces_repository'
        """).fetchone()

        assert index is not None

    print("[PASS] Workspace database initialized")
    print("[PASS] Agent workspace table verified")
    print("[PASS] Workspace database index verified")


@synchronized_provisioning
def insert_agent_workspace(connection, workspace):
    """Store workspace metadata within an existing transaction."""

    connection.execute("""
        INSERT INTO agent_workspaces (
            id,
            repository_id,
            agent_name,
            workspace_path,
            baseline_commit,
            baseline_hash,
            branch_name,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        workspace["id"],
        workspace["repository_id"],
        workspace["agent_name"],
        workspace["workspace_path"],
        workspace["baseline_commit"],
        workspace["baseline_hash"],
        workspace["branch_name"],
        workspace["status"]
    ))


@synchronized_provisioning
def save_agent_workspace(workspace):
    """Persist agent workspace metadata."""

    initialize_workspace_database()

    with get_connection() as connection:
        insert_agent_workspace(connection, workspace)

    return get_agent_workspace(
        workspace["repository_id"],
        workspace["agent_name"]
    )
