"""Persistent storage for validated agent generation results."""

import json

from backend.database import get_connection


def initialize_result_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_generation_results (
                task_id TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                response_json TEXT NOT NULL,
                prompt TEXT NOT NULL,
                context_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                budget_json TEXT NOT NULL,
                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(task_id)
                    REFERENCES agent_tasks(id)
                    ON DELETE RESTRICT
            )
        """)


def encode_json(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
    )


def save_generation_result(task_id, result):

    if result.get("edits_applied") is not False:
        raise ValueError(
            "Expected an unapplied generation result."
        )

    if result.get("code_executed") is not False:
        raise ValueError(
            "Generated code must not have been executed."
        )

    with get_connection() as connection:

        task = connection.execute(
            """
            SELECT id, workspace_id, agent_name, status,
                   cancellation_requested
            FROM agent_tasks
            WHERE id = ?
            """,
            (task_id,),
        ).fetchone()

        if task is None:
            raise ValueError("Task does not exist.")

        if task["workspace_id"] != result["workspace_id"]:
            raise ValueError("Workspace identity mismatch.")

        if task["agent_name"] != result["agent_name"]:
            raise ValueError("Agent identity mismatch.")

        if task["status"] != "validating":
            raise ValueError(
                "Task must be in validating state."
            )

        if task["cancellation_requested"]:
            raise ValueError("Task cancellation requested.")

        connection.execute(
            """
            INSERT INTO agent_generation_results (
                task_id,
                model,
                response_json,
                prompt,
                context_json,
                metrics_json,
                budget_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                result["model"],
                encode_json(result["response"]),
                result["prompt"],
                encode_json(result["effective_context"]),
                encode_json(result["metrics"]),
                encode_json(result["budget"]),
            ),
        )

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET status = 'completed',
                finished_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status = 'validating'
              AND cancellation_requested = 0
            """,
            (task_id,),
        )

        if updated.rowcount != 1:
            raise ValueError(
                "Task state changed during result storage."
            )

    return get_generation_result(task_id)


def get_generation_result(task_id):

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT *
            FROM agent_generation_results
            WHERE task_id = ?
            """,
            (task_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "task_id": row["task_id"],
        "model": row["model"],
        "response": json.loads(row["response_json"]),
        "prompt": row["prompt"],
        "effective_context": json.loads(row["context_json"]),
        "metrics": json.loads(row["metrics_json"]),
        "budget": json.loads(row["budget_json"]),
        "created_at": row["created_at"],
        "edits_applied": False,
        "code_executed": False,
    }
