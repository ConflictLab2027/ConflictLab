from backend.change_detector.text_diff_engine import split_lf_lines

"""Calculate quantitative statistics from textual differences."""


def calculate_diff_statistics(diff_result):
    """Calculate line-level statistics from a unified diff."""

    if diff_result["is_binary"]:

        return {
            "statistics_available": False,
            "original_lines": None,
            "current_lines": None,
            "added_lines": None,
            "removed_lines": None,
            "unchanged_lines": None,
            "net_line_change": None,
            "total_changed_lines": None,
            "hunk_count": None,
        }

    original_lines = len(
        diff_result["original_text"].splitlines()
    )

    current_lines = len(
        diff_result["current_text"].splitlines()
    )

    added = 0
    removed = 0
    hunks = 0
    inside_hunk = False

    for line in diff_result["unified_diff"].splitlines():

        if line.startswith("@@ "):

            hunks += 1
            inside_hunk = True
            continue

        if not inside_hunk:
            continue

        if line.startswith("+"):
            added += 1

        elif line.startswith("-"):
            removed += 1

    unchanged = original_lines - removed

    if (
        unchanged < 0
        or unchanged != current_lines - added
    ):
        raise ValueError(
            "Inconsistent textual diff statistics."
        )

    return {
        "statistics_available": True,
        "original_lines": original_lines,
        "current_lines": current_lines,
        "added_lines": added,
        "removed_lines": removed,
        "unchanged_lines": unchanged,
        "net_line_change": current_lines - original_lines,
        "total_changed_lines": added + removed,
        "hunk_count": hunks,
    }
