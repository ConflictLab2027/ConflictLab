
"""Persistent records for approved agent edit applications."""

import json

from backend.database import get_connection


class ApplicationRecordError(ValueError):
    """An application record operation was rejected."""


def initialize_application_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_edit_applications (
                task_id TEXT PRIMARY KEY,

                status TEXT NOT NULL CHECK (
                    status IN (
                        'applying',
                        'applied',
                        'rolled_back',
                        'recovery_required'
                    )
                ),

                edit_count INTEGER NOT NULL
                    CHECK (edit_count BETWEEN 1 AND 4),

                manifest_json TEXT NOT NULL,

                recovery_path TEXT,

                error_message TEXT,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                finished_at TEXT,

                FOREIGN KEY (task_id)
                    REFERENCES agent_generation_results(task_id)
                    ON DELETE RESTRICT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
                idx_edit_applications_status
            ON agent_edit_applications(status)
        """)


def get_application(task_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM agent_edit_applications
            WHERE task_id = ?
        """, (task_id,)).fetchone()

    if row is None:
        return None

    record = dict(row)

    record["manifest"] = json.loads(
        record.pop("manifest_json")
    )

    return record


def begin_application(plan, recovery_path):

    if plan.get("preflight_passed") is not True:
        raise ApplicationRecordError(
            "Successful preflight required."
        )

    if plan.get("edits_applied") is not False:
        raise ApplicationRecordError(
            "Invalid application plan state."
        )

    if plan.get("code_executed") is not False:
        raise ApplicationRecordError(
            "Generated code execution is forbidden."
        )

    if not isinstance(recovery_path, str) or not recovery_path.strip():
        raise ApplicationRecordError(
            "Recovery backup location required."
        )

    task_id = plan["task_id"]

    manifest = [
        {
            "path": edit["path"],
            "operation": edit["operation"],
            "expected_sha256": edit["expected_sha256"],
            "new_sha256": edit["new_sha256"],
        }
        for edit in plan["edits"]
    ]

    if not 1 <= len(manifest) <= 4:
        raise ApplicationRecordError("Invalid edit count.")

    if plan["edit_count"] != len(manifest):
        raise ApplicationRecordError("Edit count mismatch.")

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute("""
            SELECT status
            FROM agent_edit_applications
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        if existing is not None:
            raise ApplicationRecordError(
                "An application attempt already exists."
            )

        task = connection.execute("""
            SELECT
                t.id,
                t.workspace_id,
                t.agent_name,
                t.status,
                t.cancellation_requested
            FROM agent_tasks AS t
            JOIN agent_generation_results AS r
                ON r.task_id = t.id
            WHERE t.id = ?
        """, (task_id,)).fetchone()

        if task is None:
            raise ApplicationRecordError(
                "Generation result not found."
            )

        if (
            task["workspace_id"] != plan["workspace_id"]
            or task["agent_name"] != plan["agent_name"]
        ):
            raise ApplicationRecordError(
                "Application ownership mismatch."
            )

        if (
            task["status"] != "completed"
            or task["cancellation_requested"]
        ):
            raise ApplicationRecordError(
                "Generation task is not eligible."
            )

        connection.execute("""
            INSERT INTO agent_edit_applications (
                task_id,
                status,
                edit_count,
                manifest_json,
                recovery_path
            )
            VALUES (?, 'applying', ?, ?, ?)
        """, (
            task_id,
            len(manifest),
            json.dumps(manifest, ensure_ascii=False),
            recovery_path,
        ))

    return get_application(task_id)


def finish_application(task_id, status, error_message=None):

    if status not in {
        "applied",
        "rolled_back",
        "recovery_required",
    }:
        raise ApplicationRecordError(
            "Invalid terminal application status."
        )

    if status == "applied":

        if error_message is not None:
            raise ApplicationRecordError(
                "Successful application cannot contain an error."
            )

    else:

        if not isinstance(error_message, str) or not error_message.strip():
            raise ApplicationRecordError(
                "Application failure details required."
            )

        error_message = error_message.strip()[:1000]

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE agent_edit_applications
            SET
                status = ?,
                error_message = ?,
                finished_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
                AND status = 'applying'
        """, (
            status,
            error_message,
            task_id,
        ))

        if cursor.rowcount != 1:
            raise ApplicationRecordError(
                "Application is missing or already finalized."
            )

        connection.execute("""
            INSERT INTO activity_logs (project_id, action, message, level)
            SELECT r.project_id, 'AGENT_EDIT_APPLICATION',
                   t.agent_name || ' ' || ? || ' task ' || t.id, ?
            FROM agent_tasks t
            JOIN agent_workspaces w ON w.id = t.workspace_id
            JOIN repositories r ON r.id = w.repository_id
            WHERE t.id = ?
        """, (status, "INFO" if status == "applied" else "WARNING", task_id))

    return get_application(task_id)


def list_interrupted_applications():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT task_id
            FROM agent_edit_applications
            WHERE status IN (
                'applying',
                'recovery_required'
            )
            ORDER BY created_at, task_id
        """).fetchall()

    return [
        get_application(row["task_id"])
        for row in rows
    ]

def mark_recovery_required(task_id, error_message):
    """Persist an exceptional application recovery state."""

    if not isinstance(task_id, str) or not task_id.strip():
        raise ApplicationRecordError("Invalid task identity.")

    if (
        not isinstance(error_message, str)
        or not error_message.strip()
    ):
        raise ApplicationRecordError(
            "Recovery error details are required."
        )

    message = error_message.strip()[:1000]

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE agent_edit_applications
            SET status = 'recovery_required',
                error_message = ?,
                finished_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
              AND status IN (
                  'applying',
                  'applied',
                  'rolled_back',
                  'recovery_required'
              )
            """,
            (message, task_id),
        )

        if cursor.rowcount != 1:
            raise ApplicationRecordError(
                "Application recovery record not found."
            )

    return get_application(task_id)
