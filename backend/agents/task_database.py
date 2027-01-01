"""Persistent task storage for coding agents."""

from uuid import uuid4

from backend.database import get_connection
from backend.agents.registry import get_agent


def initialize_task_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_tasks (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL,
                agent_name TEXT NOT NULL
                    CHECK(agent_name IN ('agent_a', 'agent_b')),
                instruction TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending',
                        'preparing',
                        'generating',
                        'validating',
                        'applying',
                        'completed',
                        'failed',
                        'cancelled'
                    )),
                cancellation_requested INTEGER NOT NULL DEFAULT 0
                    CHECK(cancellation_requested IN (0, 1)),
                error_message TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                started_at TEXT,
                finished_at TEXT,

                FOREIGN KEY(workspace_id)
                    REFERENCES agent_workspaces(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_tasks_workspace
            ON agent_tasks(workspace_id, created_at)
        """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_agent_active_task
            ON agent_tasks(workspace_id)
            WHERE status IN (
                'pending',
                'preparing',
                'generating',
                'validating',
                'applying'
            )
        """)


def create_task(workspace_id, agent_name, instruction):
    agent = get_agent(agent_name)

    if not isinstance(instruction, str):
        raise ValueError("Instruction must be text.")

    instruction = instruction.strip()

    if not instruction:
        raise ValueError("Task instruction cannot be empty.")

    if len(instruction) > 4000:
        raise ValueError("Task instruction exceeds 4000 characters.")

    task_id = str(uuid4())

    with get_connection() as connection:
        workspace = connection.execute(
            """
            SELECT id, agent_name
            FROM agent_workspaces
            WHERE id = ?
            """,
            (workspace_id,)
        ).fetchone()

        if workspace is None:
            raise ValueError("Workspace does not exist.")

        if workspace["agent_name"] != agent.name:
            raise ValueError("Agent does not own this workspace.")

        connection.execute(
            """
            INSERT INTO agent_tasks (
                id, workspace_id, agent_name, instruction
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                task_id,
                workspace_id,
                agent.name,
                instruction
            )
        )

    return get_task(task_id)


def get_task(task_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM agent_tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        return dict(row) if row else None


def list_tasks(workspace_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM agent_tasks
            WHERE workspace_id = ?
            ORDER BY created_at DESC, rowid DESC
            """,
            (workspace_id,)
        ).fetchall()

        return [dict(row) for row in rows]
