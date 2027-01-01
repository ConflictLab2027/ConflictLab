"""Live Agent A workspace API acceptance tests."""

import json

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from backend.database import get_connection
from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import verify_baseline, hash_file
from backend.services.git_service import run_git

BASE_URL = "http://127.0.0.1:8000"
passed = 0


def request(path, method="GET"):
    req = Request(BASE_URL + path, method=method)

    try:
        with urlopen(req, timeout=180) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, json.loads(error.read())


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


with get_connection() as connection:
    repository = connection.execute("""
        SELECT r.*
        FROM repositories r
        JOIN baselines b ON b.repository_id = r.id
        WHERE NOT EXISTS (
            SELECT 1 FROM agent_workspaces w
            WHERE w.repository_id = r.id
            AND w.agent_name = 'agent_a'
        )
        ORDER BY r.project_id
        LIMIT 1
    """).fetchone()

assert repository is not None, "No unused repository available."

repository = dict(repository)
project_id = repository["project_id"]
baseline = get_baseline(repository["id"])

endpoint = f"/api/workspaces/project/{project_id}"

print(f"\nRepository: {repository['name']}")
print(f"Project ID: {project_id}\n")

status, data = request(endpoint + "/agent-a")
check(status == 404, "Missing workspace handled correctly")

status, data = request(endpoint)
check(status == 200 and data == [], "Initial workspace list empty")

status, workspace = request(endpoint + "/agent-a", "POST")
check(status == 201, "Agent A workspace created through API")

check(workspace["agent_name"] == "agent_a", "Agent identity verified")

check(workspace["status"] == "ready", "Workspace status ready")

check(
    workspace["baseline_commit"] == baseline["commit_id"],
    "Correct baseline commit recorded"
)

check(
    workspace["baseline_hash"] == baseline["manifest_hash"],
    "Correct baseline hash recorded"
)

destination = Path(workspace["workspace_path"])

check(destination.is_dir(), "Physical workspace exists")

check(
    run_git(destination, "rev-parse", "HEAD") == baseline["commit_id"],
    "Workspace Git commit verified"
)

check(
    run_git(destination, "symbolic-ref", "--short", "HEAD") == "agent-a",
    "Agent A branch verified"
)

check(
    all(
        hash_file(destination / item["path"]) == item["sha256"]
        for item in baseline["files"]
    ),
    "All workspace files match baseline"
)

status, retrieved = request(endpoint + "/agent-a")
check(status == 200 and retrieved == workspace, "Workspace metadata retrieved")

status, workspaces = request(endpoint)
check(status == 200 and workspace in workspaces, "Workspace listing verified")

status, data = request(endpoint + "/agent-a", "POST")
check(status == 409, "Duplicate API creation rejected")

check(
    verify_baseline(
        repository["workspace_path"], baseline
    )["integrity_valid"],
    "Original repository integrity preserved"
)

status, data = request("/api/workspaces/project/999999999")
check(status == 404, "Unknown project handled correctly")

print("\n===== LIVE WORKSPACE API TEST SUMMARY =====")
print(f"Passed: {passed}/16")
print(f"Failed: {16 - passed}")
