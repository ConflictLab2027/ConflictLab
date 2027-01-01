"""Generate verified textual differences for agent workspace files."""

from backend.services.repository_database import get_repository
from backend.services.baseline_database import get_baseline

from backend.change_detector.change_detection_service import (
    detect_all_changes,
)

from backend.change_detector.baseline_content_reader import (
    read_baseline_content,
)

from backend.change_detector.agent_content_reader import (
    read_agent_content,
)

from backend.change_detector.text_diff_engine import (
    generate_text_diff,
)

from backend.change_detector.diff_statistics import (
    calculate_diff_statistics,
)


class DiffServiceError(ValueError):
    """Raised when a requested file difference is unavailable."""


def get_file_diff(
    project_id,
    agent_name,
    relative_path,
    context_lines=3,
):
    """Return a verified baseline-relative file difference."""

    if agent_name not in {"agent_a", "agent_b"}:
        raise DiffServiceError("Unsupported agent.")

    if not isinstance(relative_path, str) or not relative_path:
        raise DiffServiceError("File path required.")

    if len(relative_path) > 4096:
        raise DiffServiceError("File path too long.")

    repository = get_repository(project_id)

    if repository is None:
        raise DiffServiceError("Imported repository not found.")

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise DiffServiceError("Repository baseline not found.")

    changes = detect_all_changes(
        project_id,
        agent_name,
    )

    if changes["baseline_hash"] != baseline["manifest_hash"]:
        raise DiffServiceError("Baseline identity mismatch.")

    if changes["baseline_commit"] != baseline["commit_id"]:
        raise DiffServiceError("Baseline commit mismatch.")

    original_path = None
    current_path = None
    expected_hash = None
    change_type = None

    for item in changes["added_files"]:

        if item["path"] == relative_path:

            current_path = item["path"]
            expected_hash = item["sha256"]
            change_type = "added"
            break

    if change_type is None:

        for item in changes["modified_files"]:

            if item["path"] == relative_path:

                original_path = item["path"]
                current_path = item["path"]
                expected_hash = item["current_sha256"]
                change_type = "modified"
                break

    if change_type is None:

        for item in changes["deleted_files"]:

            if item["path"] == relative_path:

                original_path = item["path"]
                change_type = "deleted"
                break

    if change_type is None:

        for item in changes["renamed_files"]:

            if relative_path in {
                item["original_path"],
                item["current_path"],
            }:

                original_path = item["original_path"]
                current_path = item["current_path"]
                expected_hash = item["sha256"]
                change_type = "renamed"
                break

    if change_type is None:

        raise DiffServiceError(
            "No detected change exists for the requested file."
        )

    original_content = b""
    current_content = b""

    if original_path is not None:

        original_content = read_baseline_content(
            repository,
            baseline,
            original_path,
        )

    if current_path is not None:

        current_content = read_agent_content(
            project_id,
            agent_name,
            current_path,
            expected_sha256=expected_hash,
        )

    result = generate_text_diff(
        original_content,
        current_content,
        original_path,
        current_path,
        context_lines=context_lines,
    )

    statistics = calculate_diff_statistics(result)

    result.update({
        "project_id": project_id,
        "repository_id": repository["id"],
        "agent_name": agent_name,
        "requested_path": relative_path,
        "change_type": change_type,
        "baseline_commit": baseline["commit_id"],
        "baseline_hash": baseline["manifest_hash"],
        "original_exists": original_path is not None,
        "current_exists": current_path is not None,
        "statistics": statistics,
        "read_only": True,
    })

    return result
