
"""Authorize stored generation results for isolated file application."""

import json

from backend.agents.task_database import get_task
from backend.agents.result_database import get_generation_result
from backend.agents.context_builder import require_owned_workspace
from backend.agents.edit_parser import parse_agent_response
from backend.services.file_access_service import resolve_workspace
from backend.services.workspace_paths import validate_agent_workspace


class EditAuthorizationError(ValueError):
    """The requested generation result cannot be applied."""


def authorize_generation_result(task_id, workspace_id, agent_name):
    """Resolve an authorized stored proposal without applying edits."""

    if agent_name not in {"agent_a", "agent_b"}:
        raise EditAuthorizationError("Invalid agent identity.")

    if not isinstance(task_id, str) or not task_id.strip():
        raise EditAuthorizationError("Task ID required.")

    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise EditAuthorizationError("Workspace ID required.")

    workspace = require_owned_workspace(
        workspace_id, agent_name
    )

    task = get_task(task_id)

    if task is None:
        raise EditAuthorizationError("Task does not exist.")

    if (
        task["workspace_id"] != workspace_id
        or task["agent_name"] != agent_name
    ):
        raise EditAuthorizationError("Task ownership mismatch.")

    if task["status"] != "completed":
        raise EditAuthorizationError(
            "Only completed generation tasks can be applied."
        )

    if task["cancellation_requested"]:
        raise EditAuthorizationError("Task was cancelled.")

    result = get_generation_result(task_id)

    if result is None:
        raise EditAuthorizationError(
            "Stored generation result not found."
        )

    if result["task_id"] != task_id:
        raise EditAuthorizationError("Result identity mismatch.")

    if (
        result["edits_applied"] is not False
        or result["code_executed"] is not False
    ):
        raise EditAuthorizationError("Invalid result state.")

    context = result["effective_context"]

    if (
        context["workspace_id"] != workspace_id
        or context["agent_name"] != agent_name
        or context["project_id"] != workspace["project_id"]
    ):
        raise EditAuthorizationError("Context ownership mismatch.")

    if context["instruction"] != task["instruction"]:
        raise EditAuthorizationError("Task instruction mismatch.")

    root = resolve_workspace(
        workspace["project_id"], agent_name
    )

    root = validate_agent_workspace(
        root,
        workspace["repository_id"],
        agent_name
    )

    proposal = parse_agent_response(
        json.dumps(result["response"], ensure_ascii=False)
    )

    return {
        "task": task,
        "workspace": workspace,
        "root": root,
        "result": result,
        "proposal": proposal,
    }
