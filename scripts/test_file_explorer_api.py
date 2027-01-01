"""Live repository file explorer API tests."""

import json

from urllib.request import urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

from backend.database import get_connection
from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import verify_baseline

BASE_URL = "http://127.0.0.1:8000"
passed = 0


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


def request(endpoint_path, **params):
    url = BASE_URL + endpoint_path

    if params:
        url += "?" + urlencode(params)

    try:
        with urlopen(url, timeout=30) as response:
            return response.status, json.loads(response.read())

    except HTTPError as error:
        return error.code, json.loads(error.read())


with get_connection() as connection:
    row = connection.execute("""
        SELECT r.*, p.name AS project_name
        FROM repositories r
        JOIN projects p ON p.id = r.project_id
        JOIN agent_workspaces w ON w.repository_id = r.id
        GROUP BY r.id
        HAVING COUNT(DISTINCT w.agent_name) = 2
        ORDER BY r.project_id
        LIMIT 1
    """).fetchone()

assert row is not None, "No dual-agent project found."

project_id = row["project_id"]
baseline = get_baseline(row["id"])
endpoint = f"/api/files/project/{project_id}"

print(f"Testing: {row['project_name']}\n")

trees = {}
contents = {}

for workspace in ("original", "agent_a", "agent_b"):

    print(f"\nWorkspace: {workspace}")

    status, tree = request(
        endpoint + "/tree",
        workspace=workspace
    )

    check(status == 200, "File tree available")

    check(
        tree["workspace_type"] == workspace,
        "Correct workspace identity"
    )

    check(
        tree["file_count"] == baseline["file_count"],
        "Expected file count"
    )

    check(
        ".git" not in {item["name"] for item in tree["tree"]},
        "Git metadata hidden"
    )

    status, content = request(
        endpoint + "/content",
        workspace=workspace,
        path="calculator.py"
    )

    check(status == 200, "Python file retrieved")

    check(
        content["language"] == "python",
        "Python language detected"
    )

    check(
        content["read_only"] is True,
        "Read-only preview confirmed"
    )

    trees[workspace] = tree["tree"]
    contents[workspace] = content["content"]

check(
    trees["original"] == trees["agent_a"] == trees["agent_b"],
    "All workspaces have identical starting trees"
)

check(
    contents["original"] == contents["agent_a"] == contents["agent_b"],
    "All workspaces have identical starting source"
)

unsafe_paths = [
    "../calculator.py",
    ".git/config",
    ".env",
    "C:/Windows/system.ini",
    "calculator.py:secret",
    "missing.py"
]

for path in unsafe_paths:
    status, data = request(
        endpoint + "/content",
        workspace="original",
        path=path
    )

    check(status == 400, f"Unsafe or missing path rejected: {path}")

status, data = request(
    endpoint + "/tree",
    workspace="unknown"
)

check(status == 422, "Invalid workspace type rejected")

status, data = request(
    "/api/files/project/999999/tree"
)

check(status == 404, "Unknown project rejected")

check(
    verify_baseline(
        row["workspace_path"], baseline
    )["integrity_valid"],
    "Original baseline remains verified"
)

print("\n===== LIVE FILE EXPLORER API SUMMARY =====")
print(f"Passed: {passed}/32")
print(f"Failed: {32 - passed}")

assert passed == 32
