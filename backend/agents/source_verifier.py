
"""Verify captured source integrity before applying agent edits."""

import hashlib
import re

from backend.agents.edit_paths import resolve_edit_target


class SourceVerificationError(ValueError):
    """Captured source no longer matches the current workspace."""


MAX_SOURCE_BYTES = 3500 * 4


def build_source_index(context):

    selected = context.get("selected_files")

    if not isinstance(selected, list):
        raise SourceVerificationError(
            "Invalid captured source context."
        )

    index = {}
    seen = set()

    for item in selected:

        relative = item["path"]
        expected = item["sha256"]
        content = item["content"]

        if not isinstance(relative, str) or not relative:
            raise SourceVerificationError(
                "Invalid captured source path."
            )

        if relative.casefold() in seen:
            raise SourceVerificationError(
                "Duplicate captured source path."
            )

        if not isinstance(expected, str) or not re.fullmatch(
            r"[0-9a-f]{64}", expected
        ):
            raise SourceVerificationError(
                "Invalid captured SHA-256 hash."
            )

        if not isinstance(content, str):
            raise SourceVerificationError(
                "Invalid captured source content."
            )

        raw = content.encode("utf-8")

        if len(raw) > MAX_SOURCE_BYTES:
            raise SourceVerificationError(
                "Captured source exceeds byte limit."
            )

        if hashlib.sha256(raw).hexdigest() != expected:
            raise SourceVerificationError(
                "Captured source integrity mismatch."
            )

        seen.add(relative.casefold())
        index[relative] = expected

    return index


def verify_edit_source(root, edit, source_index):

    operation = edit.operation.value
    relative = edit.path

    target = resolve_edit_target(
        root, relative, operation
    )

    if operation == "create":

        if any(
            relative.casefold() == name.casefold()
            for name in source_index
        ):
            raise SourceVerificationError(
                "Create target conflicts with captured source."
            )

        return {
            "path": relative,
            "operation": operation,
            "target": target,
            "expected_sha256": None,
            "current_sha256": None,
            "source_verified": True,
        }

    if relative not in source_index:
        raise SourceVerificationError(
            "Target was not included in generation context."
        )

    expected = source_index[relative]

    with target.open("rb") as file:
        raw = file.read(MAX_SOURCE_BYTES + 1)

    if len(raw) > MAX_SOURCE_BYTES:
        raise SourceVerificationError(
            "Current source exceeds byte limit."
        )

    current = hashlib.sha256(raw).hexdigest()

    if current != expected:
        raise SourceVerificationError(
            "Stale proposal: source file has changed."
        )

    return {
        "path": relative,
        "operation": operation,
        "target": target,
        "expected_sha256": expected,
        "current_sha256": current,
        "source_verified": True,
    }
