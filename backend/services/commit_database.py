"""Persistent metadata for independent agent commits."""

from backend.database import get_connection
from backend.services.workspace_database import (
    initialize_workspace_database,
)


def initialize_commit_database():

    initialize_workspace_database()

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_commits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id TEXT NOT NULL,
                repository_id TEXT NOT NULL,
                agent_name TEXT NOT NULL
                    CHECK(agent_name IN ('agent_a', 'agent_b')),
                branch_name TEXT NOT NULL,
                commit_id TEXT NOT NULL,
                parent_commit TEXT NOT NULL,
                tree_id TEXT NOT NULL,
                baseline_commit TEXT NOT NULL,
                manifest_hash TEXT NOT NULL,
                message TEXT NOT NULL,
                file_count INTEGER NOT NULL,
                total_bytes INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'committed',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(workspace_id, commit_id),

                FOREIGN KEY(workspace_id)
                    REFERENCES agent_workspaces(id)
                    ON DELETE RESTRICT,

                FOREIGN KEY(repository_id)
                    REFERENCES repositories(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_commits_workspace
            ON agent_commits(workspace_id, id)
        """)


def insert_agent_commit(connection, commit):

    fields = (
        "workspace_id",
        "repository_id",
        "agent_name",
        "branch_name",
        "commit_id",
        "parent_commit",
        "tree_id",
        "baseline_commit",
        "manifest_hash",
        "message",
        "file_count",
        "total_bytes",
        "status",
    )

    columns = ", ".join(fields)
    placeholders = ", ".join("?" for _ in fields)

    connection.execute(
        f"INSERT INTO agent_commits ({columns}) "
        f"VALUES ({placeholders})",
        tuple(commit[field] for field in fields),
    )


def list_agent_commits(workspace_id):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM agent_commits
            WHERE workspace_id = ?
            ORDER BY id DESC
        """, (workspace_id,)).fetchall()

        return [dict(row) for row in rows]


def get_agent_commit(workspace_id, commit_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM agent_commits
            WHERE workspace_id = ?
            AND commit_id = ?
        """, (workspace_id, commit_id)).fetchone()

        return dict(row) if row else None
