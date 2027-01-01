"""Generate baseline-relative textual code differences."""

import difflib
import hashlib


MAX_DIFF_LINES = 20000
MAX_DIFF_CHARACTERS = 4 * 1024 * 1024


class TextDiffError(ValueError):
    """Raised when a textual difference cannot be generated."""


def decode_text(content):
    """Decode supported text while preserving line endings and BOM."""

    if b"\x00" in content:
        return None

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return None

    if any(
        ord(character) < 32
        and character not in "\n\r\t\f"
        for character in text
    ):
        return None

    return text


def generate_text_diff(
    original_content,
    current_content,
    original_path,
    current_path,
    context_lines=3,
):
    """Generate a unified diff from two raw byte sequences."""

    if not isinstance(original_content, bytes):
        raise TextDiffError("Original content must be bytes.")

    if not isinstance(current_content, bytes):
        raise TextDiffError("Current content must be bytes.")

    if not isinstance(context_lines, int):
        raise TextDiffError("Context lines must be an integer.")

    if not 0 <= context_lines <= 20:
        raise TextDiffError("Context lines must be between 0 and 20.")

    original_text = decode_text(original_content)
    current_text = decode_text(current_content)

    result = {
        "original_path": original_path,
        "current_path": current_path,
        "original_size": len(original_content),
        "current_size": len(current_content),
        "original_sha256": hashlib.sha256(
            original_content
        ).hexdigest(),
        "current_sha256": hashlib.sha256(
            current_content
        ).hexdigest(),
        "content_changed": original_content != current_content,
        "is_binary": (
            original_text is None
            or current_text is None
        ),
        "context_lines": context_lines,
        "unified_diff": "",
        "original_text": None,
        "current_text": None,
        "status": "completed",
    }

    if result["is_binary"]:
        result["status"] = "binary_or_unsupported"
        return result

    original_lines = split_lf_lines(original_text)
    current_lines = split_lf_lines(current_text)

    if (
        len(original_lines) > MAX_DIFF_LINES
        or len(current_lines) > MAX_DIFF_LINES
    ):
        raise TextDiffError("File exceeds the textual diff line limit.")

    old_label = (
        "a/" + original_path
        if original_path is not None
        else "/dev/null"
    )

    new_label = (
        "b/" + current_path
        if current_path is not None
        else "/dev/null"
    )

    diff_lines = difflib.unified_diff(
        original_lines,
        current_lines,
        fromfile=old_label,
        tofile=new_label,
        n=context_lines,
        lineterm="\n",
    )

    output = []
    output_size = 0

    for line in diff_lines:

        if not line.endswith("\n"):
            line += "\n\\ No newline at end of file\n"

        output_size += len(line)

        if output_size > MAX_DIFF_CHARACTERS:
            raise TextDiffError("Generated diff exceeds the output limit.")

        output.append(line)

    result["unified_diff"] = "".join(output)
    result["original_text"] = original_text
    result["current_text"] = current_text

    return result


def split_lf_lines(text):
    if not text:
        return []

    parts = text.split("\n")
    lines = [part + "\n" for part in parts[:-1]]

    if parts[-1]:
        lines.append(parts[-1])

    return lines

