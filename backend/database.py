
"""SQLite database management for Conflict Lab."""

import sqlite3
from contextlib import contextmanager

from backend.config import settings
from backend.logger import logger


DATABASE_PATH = settings.database_path


@contextmanager
def get_connection():
    """Provide a managed database connection."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=10,
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():
    """Create the initial database schema."""

    with get_connection() as connection:

        connection.execute("PRAGMA journal_mode = WAL")

        connection.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                description TEXT NOT NULL DEFAULT '',

                language TEXT NOT NULL DEFAULT 'Python',

                agents INTEGER NOT NULL DEFAULT 2
                    CHECK (agents = 2),

                status TEXT NOT NULL DEFAULT 'created',

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS experiments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                project_id INTEGER NOT NULL,

                name TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending',

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                project_id INTEGER,

                action TEXT NOT NULL,

                message TEXT NOT NULL,

                level TEXT NOT NULL DEFAULT 'INFO',

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id)
                    ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS
                idx_experiments_project
                ON experiments(project_id);

            CREATE INDEX IF NOT EXISTS
                idx_activity_project
                ON activity_logs(project_id);
        """)

    logger.info(
        "Database initialized: %s",
        DATABASE_PATH,
    )


def check_database():
    """Check whether the database is accessible."""

    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()

        return True

    except sqlite3.Error:
        return False


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")
    print(f"Database path: {DATABASE_PATH}")
