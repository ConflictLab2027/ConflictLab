import tempfile
import shutil
from pathlib import Path

from backend.services.repository_service import (
    import_local_project,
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

with tempfile.TemporaryDirectory() as temp:
    source = Path(temp) / "sample_project"
    source.mkdir()

    (source / "main.py").write_text("print('Hello')")
    (source / "utils.py").write_text("def add(a, b): return a + b")
    (source / "README.md").write_text("Sample Python project")
    (source / ".env").write_text("TEST_SECRET=example")

    (source / "__pycache__").mkdir()
    (source / "__pycache__" / "main.pyc").write_text("cache")

    (source / ".git").mkdir()
    (source / ".git" / "config").write_text("sample")

    result = import_local_project(str(source))
    destination = Path(result["workspace_path"])

    try:
        check("Repository imported", destination.is_dir())
        check("Main Python file copied", (destination / "main.py").is_file())
        check("Utility file copied", (destination / "utils.py").is_file())
        check("README copied", (destination / "README.md").is_file())
        check("Python file count", result["python_file_count"] == 2)
        check("Total file count", result["file_count"] == 3)
        check("Environment secrets excluded", not (destination / ".env").exists())
        check("Python cache excluded", not (destination / "__pycache__").exists())
        check("Git metadata excluded", not (destination / ".git").exists())
        check("Original source unchanged",
              (source / "main.py").read_text() == "print('Hello')")
        check("Original environment file preserved", (source / ".env").exists())
        check("Unique repository ID", len(result["repository_id"]) == 32)
    finally:
        shutil.rmtree(destination)

    empty = Path(temp) / "empty_project"
    empty.mkdir()

    invalid_paths = [
        ("Non-Python project rejected", str(empty)),
        ("Missing directory rejected", str(empty / "missing")),
        ("Relative path rejected", "sample_project"),
        ("Conflict Lab self-import rejected", str(Path.cwd())),
    ]

    for name, path in invalid_paths:
        try:
            unexpected = import_local_project(path)
            shutil.rmtree(unexpected["workspace_path"])
            check(name, False)
        except RepositoryImportError:
            check(name, True)

print("\n===== TEST SUMMARY =====")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Total:  {passed + failed}")

raise SystemExit(1 if failed else 0)
