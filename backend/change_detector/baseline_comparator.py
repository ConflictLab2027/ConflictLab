"""Baseline-relative workspace comparison."""

import hashlib
import json


class ChangeDetectionError(ValueError):
    """Raised when change detection cannot be completed."""


def prepare_comparison(baseline, snapshot):

    baseline_files = baseline["files"]
    current_files = snapshot["files"]

    canonical = json.dumps(
        baseline_files,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    calculated_hash = hashlib.sha256(canonical).hexdigest()

    if calculated_hash != baseline["manifest_hash"]:
        raise ChangeDetectionError(
            "Stored baseline manifest integrity check failed."
        )

    expected = {
        item["path"]: item
        for item in baseline_files
    }

    current = {
        item["path"]: item
        for item in current_files
    }

    if len(expected) != len(baseline_files):
        raise ChangeDetectionError(
            "Duplicate baseline file paths detected."
        )

    if len(current) != len(current_files):
        raise ChangeDetectionError(
            "Duplicate workspace file paths detected."
        )

    return expected, current


def compare_file_additions(baseline, snapshot):

    expected, current = prepare_comparison(
        baseline,
        snapshot,
    )

    added_paths = sorted(
        current.keys() - expected.keys()
    )

    additions = [
        {
            **current[path],
            "change_type": "added",
        }
        for path in added_paths
    ]

    return {
        "repository_id": snapshot["repository_id"],
        "agent_name": snapshot["agent_name"],
        "baseline_hash": baseline["manifest_hash"],
        "baseline_file_count": len(expected),
        "current_file_count": len(current),
        "added_count": len(additions),
        "added_bytes": sum(
            item["size"] for item in additions
        ),
        "added_files": additions,
        "status": "completed",
    }



def compare_file_modifications(baseline, snapshot):
    """Detect content changes in existing baseline files."""

    expected, current = prepare_comparison(
        baseline,
        snapshot,
    )

    common_paths = sorted(
        expected.keys() & current.keys()
    )

    modifications = []

    for path in common_paths:

        original = expected[path]
        updated = current[path]

        if (
            original["sha256"] == updated["sha256"]
            and original["size"] == updated["size"]
        ):
            continue

        modifications.append({
            "path": path,
            "original_size": original["size"],
            "current_size": updated["size"],
            "size_difference": (
                updated["size"] - original["size"]
            ),
            "original_sha256": original["sha256"],
            "current_sha256": updated["sha256"],
            "change_type": "modified",
        })

    return {
        "repository_id": snapshot["repository_id"],
        "agent_name": snapshot["agent_name"],
        "baseline_hash": baseline["manifest_hash"],
        "baseline_file_count": len(expected),
        "current_file_count": len(current),
        "modified_count": len(modifications),
        "modified_files": modifications,
        "status": "completed",
    }


def compare_file_deletions(baseline, snapshot):
    """Detect baseline files missing from an agent workspace."""

    expected, current = prepare_comparison(
        baseline,
        snapshot,
    )

    deleted_paths = sorted(
        expected.keys() - current.keys()
    )

    deletions = [
        {
            **expected[path],
            "change_type": "deleted",
        }
        for path in deleted_paths
    ]

    return {
        "repository_id": snapshot["repository_id"],
        "agent_name": snapshot["agent_name"],
        "baseline_hash": baseline["manifest_hash"],
        "baseline_file_count": len(expected),
        "current_file_count": len(current),
        "deleted_count": len(deletions),
        "deleted_bytes": sum(
            item["size"] for item in deletions
        ),
        "deleted_files": deletions,
        "status": "completed",
    }


def compare_file_renames(baseline, snapshot):
    """Identify unambiguous exact-content rename candidates."""

    expected, current = prepare_comparison(
        baseline,
        snapshot,
    )

    deleted_paths = sorted(
        expected.keys() - current.keys()
    )

    added_paths = sorted(
        current.keys() - expected.keys()
    )

    deleted_groups = {}
    added_groups = {}

    for path in deleted_paths:

        entry = expected[path]

        key = (
            entry["sha256"],
            entry["size"],
        )

        deleted_groups.setdefault(key, []).append(path)

    for path in added_paths:

        entry = current[path]

        key = (
            entry["sha256"],
            entry["size"],
        )

        added_groups.setdefault(key, []).append(path)

    renames = []
    ambiguous = []

    matching_keys = sorted(
        deleted_groups.keys() & added_groups.keys()
    )

    for key in matching_keys:

        old_paths = deleted_groups[key]
        new_paths = added_groups[key]

        if len(old_paths) == 1 and len(new_paths) == 1:

            renames.append({
                "original_path": old_paths[0],
                "current_path": new_paths[0],
                "sha256": key[0],
                "size": key[1],
                "change_type": "renamed",
                "match_type": "exact_content",
            })

        else:

            ambiguous.append({
                "original_paths": old_paths,
                "current_paths": new_paths,
                "sha256": key[0],
                "size": key[1],
                "reason": "Multiple possible rename matches.",
            })

    renames.sort(
        key=lambda item: item["original_path"]
    )

    return {
        "repository_id": snapshot["repository_id"],
        "agent_name": snapshot["agent_name"],
        "baseline_hash": baseline["manifest_hash"],
        "baseline_file_count": len(expected),
        "current_file_count": len(current),
        "renamed_count": len(renames),
        "renamed_files": renames,
        "ambiguous_count": len(ambiguous),
        "ambiguous_matches": ambiguous,
        "status": "completed",
    }


def compare_all_changes(baseline, snapshot):
    """Classify workspace changes without double counting."""

    additions = compare_file_additions(
        baseline, snapshot
    )

    modifications = compare_file_modifications(
        baseline, snapshot
    )

    deletions = compare_file_deletions(
        baseline, snapshot
    )

    renames = compare_file_renames(
        baseline, snapshot
    )

    renamed_original_paths = {
        item["original_path"]
        for item in renames["renamed_files"]
    }

    renamed_current_paths = {
        item["current_path"]
        for item in renames["renamed_files"]
    }

    added_files = [
        item for item in additions["added_files"]
        if item["path"] not in renamed_current_paths
    ]

    deleted_files = [
        item for item in deletions["deleted_files"]
        if item["path"] not in renamed_original_paths
    ]

    modified_files = modifications["modified_files"]
    renamed_files = renames["renamed_files"]

    total_changes = (
        len(added_files)
        + len(modified_files)
        + len(deleted_files)
        + len(renamed_files)
    )

    return {
        "repository_id": snapshot["repository_id"],
        "agent_name": snapshot["agent_name"],
        "baseline_hash": baseline["manifest_hash"],

        "baseline_file_count":
            additions["baseline_file_count"],

        "current_file_count":
            additions["current_file_count"],

        "added_count": len(added_files),
        "modified_count": len(modified_files),
        "deleted_count": len(deleted_files),
        "renamed_count": len(renamed_files),

        "added_bytes": sum(
            item["size"] for item in added_files
        ),

        "deleted_bytes": sum(
            item["size"] for item in deleted_files
        ),

        "added_files": added_files,
        "modified_files": modified_files,
        "deleted_files": deleted_files,
        "renamed_files": renamed_files,

        "ambiguous_count": renames["ambiguous_count"],
        "ambiguous_matches": renames["ambiguous_matches"],

        "total_changes": total_changes,
        "status": "completed",
    }
