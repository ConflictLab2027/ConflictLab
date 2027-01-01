"""Detect file additions in isolated agent workspaces."""

from backend.services.repository_database import get_repository
from backend.services.baseline_database import get_baseline
from backend.services.workspace_database import get_agent_workspace

from backend.change_detector.workspace_scanner import (
    scan_agent_workspace,
)

from backend.change_detector.baseline_comparator import (
    compare_file_additions,
    ChangeDetectionError,
)


def detect_file_additions(project_id, agent_name):

    if agent_name not in {"agent_a", "agent_b"}:
        raise ChangeDetectionError("Unsupported agent.")

    repository = get_repository(project_id)

    if repository is None:
        raise ChangeDetectionError(
            "Project has no imported repository."
        )

    repository_id = repository["id"]

    baseline = get_baseline(repository_id)

    if baseline is None:
        raise ChangeDetectionError(
            "Repository baseline is missing."
        )

    workspace = get_agent_workspace(
        repository_id,
        agent_name,
    )

    if workspace is None:
        raise ChangeDetectionError(
            "Agent workspace has not been created."
        )

    if workspace["baseline_commit"] != baseline["commit_id"]:
        raise ChangeDetectionError(
            "Workspace baseline commit mismatch."
        )

    if workspace["baseline_hash"] != baseline["manifest_hash"]:
        raise ChangeDetectionError(
            "Workspace baseline hash mismatch."
        )

    snapshot = scan_agent_workspace(workspace)

    result = compare_file_additions(
        baseline,
        snapshot,
    )

    return {
        **result,
        "project_id": project_id,
        "baseline_commit": baseline["commit_id"],
    }
