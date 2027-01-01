"""Detect baseline-relative file modifications."""

from backend.services.repository_database import get_repository
from backend.services.baseline_database import get_baseline
from backend.services.workspace_database import get_agent_workspace

from backend.change_detector.workspace_scanner import (
    scan_agent_workspace,
)

from backend.change_detector.baseline_comparator import (
    ChangeDetectionError,
    compare_file_modifications,
)


def detect_file_modifications(project_id, agent_name):

    if agent_name not in {"agent_a", "agent_b"}:
        raise ChangeDetectionError(
            "Unsupported agent."
        )

    repository = get_repository(project_id)

    if repository is None:
        raise ChangeDetectionError(
            "Imported repository not found."
        )

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise ChangeDetectionError(
            "Repository baseline not found."
        )

    workspace = get_agent_workspace(
        repository["id"],
        agent_name,
    )

    if workspace is None:
        raise ChangeDetectionError(
            "Agent workspace not found."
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

    result = compare_file_modifications(
        baseline,
        snapshot,
    )

    result["project_id"] = project_id
    result["baseline_commit"] = baseline["commit_id"]

    return result
