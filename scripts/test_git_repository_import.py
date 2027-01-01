"""Functional and security tests for Git repository importing."""

import shutil
from pathlib import Path

from backend.services.git_repository_service import (
    validate_git_url,
    import_git_repository,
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


valid = "https://github.com/pallets/flask.git"

check(
    "Valid GitHub URL accepted",
    validate_git_url(valid) == valid
)

check(
    "Missing Git extension normalized",
    validate_git_url("https://github.com/pallets/flask") == valid
)

check(
    "Trailing slash normalized",
    validate_git_url("https://github.com/pallets/flask/") == valid
)

invalid_urls = [
    ("HTTP URL rejected", "http://github.com/pallets/flask"),
    ("SSH URL rejected", "git@github.com:pallets/flask.git"),
    ("Local path rejected", "C:/projects/sample"),
    ("File protocol rejected", "file:///projects/sample"),
    ("Unsupported host rejected", "https://gitlab.com/user/project"),
    ("Credentials rejected", "https://user:password@github.com/user/project"),
    ("Query rejected", "https://github.com/user/project?test=1"),
    ("Fragment rejected", "https://github.com/user/project#main"),
    ("Incomplete URL rejected", "https://github.com/user"),
    ("Path traversal rejected", "https://github.com/user/.."),
    ("Extra path rejected", "https://github.com/user/project/tree/main"),
    ("Fake GitHub host rejected", "https://github.com.example.com/user/project"),
]

for name, url in invalid_urls:
    try:
        validate_git_url(url)
        check(name, False)
    except RepositoryImportError:
        check(name, True)

print("\nCloning public test repository...")
print("This may take up to 120 seconds.\n")

try:
    result = import_git_repository(
        "https://github.com/pallets/itsdangerous.git"
    )

    destination = Path(result["workspace_path"])

    try:
        check("Public repository cloned", destination.is_dir())
        check("Python files imported", result["python_file_count"] > 0)
        check("Repository name correct", result["name"] == "itsdangerous")
        check("Git source type correct", result["source_type"] == "git")
        check("Original Git metadata excluded", not (destination / ".git").exists())
        check("Repository contains files", result["file_count"] > 0)
    finally:
        shutil.rmtree(destination)

except Exception as error:
    check(f"Live Git import: {error}", False)

print("\n===== GIT IMPORT TEST SUMMARY =====")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Total:  {passed + failed}")

raise SystemExit(1 if failed else 0)
