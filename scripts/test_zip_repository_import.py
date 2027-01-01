"""Functional and security tests for ZIP repository imports."""

import tempfile
import shutil
import zipfile
import stat

from pathlib import Path

from backend.services.zip_repository_service import (
    import_zip_repository,
    RepositoryImportError,
)

passed = 0
failed = 0


def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print(f"[PASS] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name}")


def expect_rejection(name, path):
    try:
        result = import_zip_repository(str(path))
        shutil.rmtree(result["workspace_path"])
        check(name, False)
    except RepositoryImportError:
        check(name, True)


with tempfile.TemporaryDirectory() as temp:

    root = Path(temp)
    archive = root / "calculator.zip"

    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("calculator/main.py", "print('Hello')")
        zipped.writestr("calculator/utils.py", "def add(a,b): return a+b")
        zipped.writestr("calculator/README.md", "Calculator project")
        zipped.writestr("calculator/.env", "TEST_SECRET=example")
        zipped.writestr("calculator/__pycache__/main.pyc", "cache")
        zipped.writestr("calculator/.git/config", "sample")

    original_bytes = archive.read_bytes()

    result = import_zip_repository(str(archive))
    destination = Path(result["workspace_path"])

    try:
        check("ZIP imported successfully", destination.is_dir())
        check("Main Python file extracted", (destination / "main.py").exists())
        check("Utility file extracted", (destination / "utils.py").exists())
        check("README extracted", (destination / "README.md").exists())
        check("Python file count", result["python_file_count"] == 2)
        check("Total file count", result["file_count"] == 3)
        check("Environment secrets excluded", not (destination / ".env").exists())
        check("Cache excluded", not (destination / "__pycache__").exists())
        check("Git metadata excluded", not (destination / ".git").exists())
        check("ZIP source type", result["source_type"] == "zip")
        check("Original archive unchanged", archive.read_bytes() == original_bytes)
        check("Repository name preserved", result["name"] == "calculator")
    finally:
        shutil.rmtree(destination)

    invalid = root / "invalid.zip"
    invalid.write_text("Not a ZIP archive")
    expect_rejection("Invalid ZIP rejected", invalid)

    expect_rejection("Missing ZIP rejected", root / "missing.zip")

    traversal = root / "traversal.zip"
    with zipfile.ZipFile(traversal, "w") as zipped:
        zipped.writestr("../escape.py", "print('unsafe')")
    expect_rejection("Path traversal rejected", traversal)

    absolute = root / "absolute.zip"
    with zipfile.ZipFile(absolute, "w") as zipped:
        zipped.writestr("/escape.py", "print('unsafe')")
    expect_rejection("Absolute archive path rejected", absolute)

    duplicate = root / "duplicate.zip"
    with zipfile.ZipFile(duplicate, "w") as zipped:
        zipped.writestr("main.py", "print(1)")
        zipped.writestr("MAIN.py", "print(2)")
    expect_rejection("Duplicate paths rejected", duplicate)

    symlink = root / "symlink.zip"
    with zipfile.ZipFile(symlink, "w") as zipped:
        info = zipfile.ZipInfo("link.py")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zipped.writestr(info, "target.py")
    expect_rejection("Symbolic link rejected", symlink)

    empty = root / "empty.zip"
    with zipfile.ZipFile(empty, "w") as zipped:
        zipped.writestr("README.md", "No Python files")
    expect_rejection("Non-Python repository rejected", empty)

    reserved = root / "reserved.zip"
    with zipfile.ZipFile(reserved, "w") as zipped:
        zipped.writestr("CON.py", "print(1)")
    expect_rejection("Windows reserved filename rejected", reserved)

print("\n===== ZIP IMPORT TEST SUMMARY =====")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Total:  {passed + failed}")

raise SystemExit(1 if failed else 0)
