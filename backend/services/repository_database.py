"""Repository database management for Conflict Lab."""

from backend.database import get_connection


def initialize_repository_database():
    """Create the repository metadata table."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS repositories (
                id TEXT PRIMARY KEY,
                project_id INTEGER NOT NULL UNIQUE,
                name TEXT NOT NULL,
                source_type TEXT NOT NULL
                    CHECK(source_type IN ('local', 'zip', 'git')),
                workspace_path TEXT NOT NULL UNIQUE,
                file_count INTEGER NOT NULL DEFAULT 0,
                python_file_count INTEGER NOT NULL DEFAULT 0,
                total_bytes INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'imported',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id)
                    REFERENCES projects(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_repositories_project
            ON repositories(project_id)
        """)


def get_repository(project_id: int):
    """Retrieve repository metadata for a project."""

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM repositories
            WHERE project_id = ?
        """, (project_id,)).fetchone()

        return dict(row) if row else None


if __name__ == "__main__":
    initialize_repository_database()

    with get_connection() as connection:
        table = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'repositories'
        """).fetchone()

        if table is None:
            raise RuntimeError("Repository table was not created.")

    print("[PASS] Repository database initialized")
    print("[PASS] Repository metadata table verified")
