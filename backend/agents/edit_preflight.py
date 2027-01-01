
"""Read-only preflight validation for complete agent edit batches."""

import hashlib

from backend.agents.edit_paths import file_identity, parent_identity

from backend.agents.edit_authorization import (
    authorize_generation_result,
)

from backend.agents.source_verifier import (
    build_source_index,
    verify_edit_source,
)


class EditPreflightError(ValueError):
    """A proposed edit batch failed preflight validation."""


def build_application_plan(authorized):

    root = authorized["root"]
    workspace_identity = file_identity(root)
    proposal = authorized["proposal"]

    context = authorized["result"]["effective_context"]

    source_index = build_source_index(context)

    planned_edits = []
    seen = set()

    for edit in proposal.edits:

        verified = verify_edit_source(
            root, edit, source_index
        )

        relative = verified["path"]
        operation = verified["operation"]

        canonical = str(
            verified["target"]
        ).casefold()

        if canonical in seen:
            raise EditPreflightError(
                "Duplicate resolved edit target."
            )

        seen.add(canonical)

        content = (
            None
            if operation == "delete"
            else edit.content.encode("utf-8")
        )

        if content is not None and relative.lower().endswith(".py"):
            try:
                compile(content, relative, "exec")
            except (SyntaxError, ValueError) as error:
                raise EditPreflightError(
                    "Proposed Python source failed compilation."
                ) from error

        parents = parent_identity(root, verified["target"])
        if parents[0] != workspace_identity:
            raise EditPreflightError("Workspace changed during preflight.")
        planned_edits.append({
            "parents": parents,
            "source_identity": (
                None if operation == "create" else file_identity(verified["target"])
            ),
            "path": relative,
            "operation": operation,
            "target": verified["target"],
            "expected_sha256": verified["expected_sha256"],
            "current_sha256": verified["current_sha256"],
            "new_sha256": (
                hashlib.sha256(content).hexdigest()
                if content is not None
                else None
            ),
            "new_content": content,
            "source_verified": True,
        })

    if not planned_edits:
        raise EditPreflightError(
            "Application plan contains no edits."
        )

    counts = {
        operation: sum(
            edit["operation"] == operation
            for edit in planned_edits
        )
        for operation in ("create", "modify", "delete")
    }

    return {
        "task_id": authorized["task"]["id"],
        "workspace_id": authorized["workspace"]["id"],
        "agent_name": authorized["workspace"]["agent_name"],
        "project_id": authorized["workspace"]["project_id"],
        "root": root,
        "summary": proposal.summary,
        "edits": planned_edits,
        "edit_count": len(planned_edits),
        "operation_counts": counts,
        "preflight_passed": True,
        "edits_applied": False,
        "code_executed": False,
    }


def preflight_generation_result(
    task_id, workspace_id, agent_name
):

    authorized = authorize_generation_result(
        task_id, workspace_id, agent_name
    )

    return build_application_plan(authorized)
