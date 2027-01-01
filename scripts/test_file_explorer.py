"""Repository file explorer functional and security tests."""

import tempfile

from pathlib import Path
from unittest.mock import patch

from backend.services.file_access_service import (
    resolve_file_path,
    resolve_workspace,
    FileAccessError
)

from backend.services.file_tree_service import build_file_tree
from backend.services.file_content_service import read_file_content

passed = 0


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


def reject(function, message):
    try:
        function()
    except FileAccessError:
        check(True, message)
    else:
        raise AssertionError(message)


with tempfile.TemporaryDirectory() as temporary:

    root = Path(temporary).resolve()

    (root / "src").mkdir()
    (root / ".git").mkdir()

    (root / "main.py").write_bytes(b"print('Conflict Lab')\n")
    (root / "README.md").write_bytes(b"# Test repository")
    (root / "src" / "utils.py").write_bytes(b"def add(a, b):\n    return a + b\n")
    (root / ".git" / "config").write_bytes(b"private")
    (root / ".env").write_bytes(b"SECRET=test")
    (root / "credentials.json").write_bytes(b"{}")
    (root / "private.pem").write_bytes(b"private")
    (root / "binary.dat").write_bytes(b"\x00\x01\x02")
    (root / "invalid.txt").write_bytes(b"\xff\xfe")
    (root / "large.txt").write_bytes(b"a" * (2 * 1024 * 1024 + 1))
    (root / "empty.txt").touch()

    check(
        resolve_file_path(root, "main.py") == root / "main.py",
        "Root-level file resolved"
    )

    check(
        resolve_file_path(root, "src/utils.py")
        == root / "src" / "utils.py",
        "Nested file resolved"
    )

    unsafe_paths = [
        ("../outside.py", "Parent traversal rejected"),
        ("src/../../outside.py", "Nested traversal rejected"),
        ("C:/Windows/system.ini", "Windows absolute path rejected"),
        ("/etc/passwd", "Absolute path rejected"),
        ("//server/share/file.py", "UNC path rejected"),
        ("src\\utils.py", "Backslash path rejected"),
        (".git/config", "Git metadata access rejected"),
        (".GIT/config", "Case-insensitive Git restriction"),
        (".env", "Environment secrets rejected"),
        ("credentials.json", "Credentials rejected"),
        ("private.pem", "Private key rejected"),
        ("main.py:secret", "Alternate data stream rejected"),
        ("CON", "Reserved Windows filename rejected"),
        ("src", "Directory cannot be opened as file"),
        ("missing.py", "Missing file rejected"),
        ("", "Empty path rejected")
    ]

    for path, message in unsafe_paths:
        reject(
            lambda p=path: resolve_file_path(root, p),
            message
        )

    reject(
        lambda: resolve_workspace(1, "unknown"),
        "Unsupported workspace rejected"
    )

    with patch(
        "backend.services.file_tree_service.resolve_workspace",
        return_value=root
    ), patch(
        "backend.services.file_content_service.resolve_workspace",
        return_value=root
    ):

        tree = build_file_tree(1, "original")

        check(tree["file_count"] == 7, "Correct visible file count")

        check(
            tree["directory_count"] == 1,
            "Correct visible directory count"
        )

        names = {item["name"] for item in tree["tree"]}

        check(".git" not in names, "Git directory hidden")
        check(".env" not in names, "Environment file hidden")
        check("credentials.json" not in names, "Credentials hidden")
        check("private.pem" not in names, "Private key hidden")

        check(
            tree["tree"][0]["type"] == "directory",
            "Directories sorted before files"
        )

        folder = tree["tree"][0]

        check(
            folder["children"][0]["path"] == "src/utils.py",
            "Nested tree structure verified"
        )

        data = read_file_content(1, "original", "main.py")

        check(
            data["content"] == "print('Conflict Lab')\n",
            "Exact Python content retrieved"
        )

        check(data["language"] == "python", "Python language detected")
        check(data["encoding"] == "UTF-8", "UTF-8 encoding reported")
        check(data["read_only"] is True, "Read-only status verified")
        check(data["line_count"] == 1, "Line count verified")

        markdown = read_file_content(1, "original", "README.md")

        check(
            markdown["language"] == "markdown",
            "Markdown language detected"
        )

        nested = read_file_content(1, "agent_a", "src/utils.py")

        check(
            nested["workspace_type"] == "agent_a",
            "Agent A workspace metadata preserved"
        )

        empty = read_file_content(1, "agent_b", "empty.txt")

        check(empty["content"] == "", "Empty file supported")

        reject(
            lambda: read_file_content(1, "original", "binary.dat"),
            "Binary preview rejected"
        )

        reject(
            lambda: read_file_content(1, "original", "invalid.txt"),
            "Invalid UTF-8 rejected"
        )

        reject(
            lambda: read_file_content(1, "original", "large.txt"),
            "Oversized preview rejected"
        )

        reject(
            lambda: read_file_content(1, "original", ".env"),
            "Restricted content retrieval rejected"
        )

        check(
            (root / "main.py").read_bytes()
            == b"print('Conflict Lab')\n",
            "Source file remains unchanged"
        )

print("\n===== FILE EXPLORER TEST SUMMARY =====")
print(f"Passed: {passed}/40")
print(f"Failed: {40 - passed}")

assert passed == 40
