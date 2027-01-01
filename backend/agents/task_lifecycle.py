"""Controlled lifecycle management for agent tasks."""

from backend.database import get_connection
from backend.agents.task_database import get_task


ACTIVE_STATES = frozenset({
    "pending",
    "preparing",
    "generating",
    "validating",
    "applying",
})

TERMINAL_STATES = frozenset({
    "completed",
    "failed",
    "cancelled",
})

ALLOWED_TRANSITIONS = {
    "pending": {"preparing"},
    "preparing": {"generating"},
    "generating": {"validating"},
    "validating": set(),
    "applying": set(),
    "completed": set(),
    "failed": set(),
    "cancelled": set(),
}


class TaskLifecycleError(ValueError):
    pass


class TaskCancellationRequested(TaskLifecycleError):
    pass


def require_task(task_id):

    task = get_task(task_id)

    if task is None:
        raise TaskLifecycleError("Task does not exist.")

    return task


def check_cancellation(task_id):

    task = require_task(task_id)

    if (
        task["cancellation_requested"]
        or task["status"] == "cancelled"
    ):
        raise TaskCancellationRequested(
            "Task cancellation requested."
        )

    return task


def transition_task(task_id, new_status):

    task = check_cancellation(task_id)

    current = task["status"]

    if new_status not in ALLOWED_TRANSITIONS.get(
        current, set()
    ):
        raise TaskLifecycleError(
            f"Invalid transition: {current} -> {new_status}"
        )

    with get_connection() as connection:

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET status = ?,
                started_at = CASE
                    WHEN ? = 'preparing'
                    THEN COALESCE(
                        started_at,
                        CURRENT_TIMESTAMP
                    )
                    ELSE started_at
                END
            WHERE id = ?
              AND status = ?
              AND cancellation_requested = 0
            """,
            (
                new_status,
                new_status,
                task_id,
                current,
            ),
        )

        if updated.rowcount != 1:
            raise TaskLifecycleError(
                "Task state changed during transition."
            )

    return require_task(task_id)


def request_cancellation(task_id):

    require_task(task_id)

    with get_connection() as connection:

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET cancellation_requested = 1,
                status = CASE
                    WHEN status = 'pending'
                    THEN 'cancelled'
                    ELSE status
                END,
                finished_at = CASE
                    WHEN status = 'pending'
                    THEN CURRENT_TIMESTAMP
                    ELSE finished_at
                END
            WHERE id = ?
              AND status IN (
                  'pending',
                  'preparing',
                  'generating',
                  'validating'
              )
            """,
            (task_id,),
        )

        if updated.rowcount != 1:
            raise TaskLifecycleError(
                "Task cannot be cancelled in its current state."
            )

    return require_task(task_id)


def acknowledge_cancellation(task_id):

    task = require_task(task_id)

    if task["status"] == "cancelled":
        return task

    with get_connection() as connection:

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET status = 'cancelled',
                finished_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND cancellation_requested = 1
              AND status IN (
                  'pending',
                  'preparing',
                  'generating',
                  'validating'
              )
            """,
            (task_id,),
        )

        if updated.rowcount != 1:
            raise TaskLifecycleError(
                "Task cancellation cannot be acknowledged."
            )

    return require_task(task_id)


def fail_task(task_id, error_message):

    require_task(task_id)

    message = str(error_message).strip()[:1000]

    if not message:
        message = "Agent execution failed."

    with get_connection() as connection:

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET status = CASE
                    WHEN cancellation_requested = 1
                    THEN 'cancelled'
                    ELSE 'failed'
                END,
                error_message = CASE
                    WHEN cancellation_requested = 1
                    THEN NULL
                    ELSE ?
                END,
                finished_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status IN (
                  'pending',
                  'preparing',
                  'generating',
                  'validating'
              )
            """,
            (message, task_id),
        )

        if updated.rowcount != 1:
            raise TaskLifecycleError(
                "Task cannot be marked as failed."
            )

    return require_task(task_id)


def recover_interrupted_tasks():
    """Recover preview tasks at exclusive backend startup."""

    with get_connection() as connection:

        updated = connection.execute(
            """
            UPDATE agent_tasks
            SET status = CASE
                    WHEN cancellation_requested = 1
                    THEN 'cancelled'
                    ELSE 'failed'
                END,
                error_message = CASE
                    WHEN cancellation_requested = 1
                    THEN NULL
                    ELSE 'Backend stopped before task completion.'
                END,
                finished_at = CURRENT_TIMESTAMP
            WHERE status IN (
                'pending',
                'preparing',
                'generating',
                'validating'
            )
            """
        )

        return updated.rowcount
