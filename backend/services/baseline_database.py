"""Persistent baseline storage for Conflict Lab."""

import json

from backend.database import get_connection
from backend.services.repository_database import (
    initialize_repository_database,
)


def initialize_baseline_database():

    initialize_repository_database()

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS baselines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repository_id TEXT NOT NULL UNIQUE,
                commit_id TEXT NOT NULL,
                tree_id TEXT NOT NULL,
                baseline_tag TEXT NOT NULL,
                manifest_hash TEXT NOT NULL,
                manifest_json TEXT NOT NULL,
                file_count INTEGER NOT NULL,
                total_bytes INTEGER NOT NULL,
                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (repository_id)
                    REFERENCES repositories(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS prevent_baseline_update
            BEFORE UPDATE ON baselines
            BEGIN
                SELECT RAISE(ABORT, 'Baseline cannot be modified');
            END
        """)

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS prevent_baseline_delete
            BEFORE DELETE ON baselines
            BEGIN
                SELECT RAISE(ABORT, 'Baseline cannot be deleted');
            END
        """)


def insert_baseline(connection, repository_id, baseline):

    connection.execute("""
        INSERT INTO baselines (
            repository_id,
            commit_id,
            tree_id,
            baseline_tag,
            manifest_hash,
            manifest_json,
            file_count,
            total_bytes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        repository_id,
        baseline["commit_id"],
        baseline["tree_id"],
        baseline["baseline_tag"],
        baseline["manifest_hash"],
        json.dumps(
            baseline["files"],
            ensure_ascii=False,
            sort_keys=True,
        ),
        baseline["file_count"],
        baseline["total_bytes"],
    ))


def save_baseline(repository_id, baseline):

    with get_connection() as connection:
        insert_baseline(connection, repository_id, baseline)


def get_baseline(repository_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT * FROM baselines
            WHERE repository_id = ?
        """, (repository_id,)).fetchone()

    if row is None:
        return None

    result = dict(row)
    result["files"] = json.loads(
        result.pop("manifest_json")
    )

    return result


if __name__ == "__main__":

    initialize_baseline_database()

    with get_connection() as connection:

        objects = connection.execute("""
            SELECT name FROM sqlite_master
            WHERE name IN (
                'baselines',
                'prevent_baseline_update',
                'prevent_baseline_delete'
            )
        """).fetchall()

        assert len(objects) == 3

    print("[PASS] Baseline database table created")
    print("[PASS] Baseline update protection enabled")
    print("[PASS] Baseline deletion protection enabled")
