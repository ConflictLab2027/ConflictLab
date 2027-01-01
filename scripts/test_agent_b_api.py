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


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


def request(path, method="GET"):
    try:
        req = Request(BASE_URL + path, method=method)

        with urlopen(req, timeout=120) as response:
            return response.status, json.loads(response.read())

    except HTTPError as error:
        return error.code, json.loads(error.read())


with get_connection() as connection:
    row = connection.execute("""
        SELECT r.*, p.name AS project_name
        FROM repositories r
        JOIN projects p ON p.id = r.project_id
        JOIN agent_workspaces a ON a.repository_id = r.id
        WHERE a.agent_name = 'agent_a'
        AND NOT EXISTS (
            SELECT 1 FROM agent_workspaces b
            WHERE b.repository_id = r.id
            AND b.agent_name = 'agent_b'
        )
        ORDER BY r.project_id
        LIMIT 1
    """).fetchone()

assert row is not None, "No eligible repository found."

project_id = row["project_id"]
baseline = get_baseline(row["id"])

endpoint = f"/api/workspaces/project/{project_id}"

print(f"Testing project: {row['project_name']}\n")

status, agent_a = request(endpoint + "/agent-a")
check(status == 200, "Existing Agent A workspace available")

status, data = request(endpoint + "/agent-b")
check(status == 404, "Missing Agent B handled correctly")

status, agent_b = request(endpoint + "/agent-b", "POST")
check(status == 201, "Agent B created through live API")

check(agent_b["agent_name"] == "agent_b", "Agent B identity correct")
check(agent_b["status"] == "ready", "Agent B status ready")

check(
    agent_b["baseline_commit"] == baseline["commit_id"],
    "Correct baseline commit"
)

check(
    agent_b["baseline_hash"] == baseline["manifest_hash"],
    "Correct baseline hash"
)

workspace = Path(agent_b["workspace_path"])

check(workspace.is_dir(), "Physical workspace exists")

check(
    agent_a["workspace_path"] != agent_b["workspace_path"],
    "Independent agent workspace paths"
)

check(
    run_git(workspace, "symbolic-ref", "--short", "HEAD") == "agent-b",
    "Agent B Git branch verified"
)

check(
    run_git(workspace, "rev-parse", "HEAD") == baseline["commit_id"],
    "Agent B Git commit verified"
)

check(
    all(
        hash_file(workspace / item["path"]) == item["sha256"]
        for item in baseline["files"]
    ),
    "Agent B file integrity verified"
)

status, retrieved = request(endpoint + "/agent-b")

check(
    status == 200 and retrieved == agent_b,
    "Agent B metadata retrieval verified"
)

status, workspaces = request(endpoint)

check(
    status == 200 and len(workspaces) == 2,
    "Both workspaces available through API"
)

check(
    {w["agent_name"] for w in workspaces} == {"agent_a", "agent_b"},
    "Both agent identities verified"
)

status, data = request(endpoint + "/agent-b", "POST")
check(status == 409, "Duplicate Agent B creation rejected")

status, retrieved_a = request(endpoint + "/agent-a")

check(
    status == 200 and retrieved_a == agent_a,
    "Existing Agent A metadata unchanged"
)

check(
    verify_baseline(row["workspace_path"], baseline)["integrity_valid"],
    "Original repository remains verified"
)

status, data = request("/api/workspaces/project/999999/agent-b")
check(status == 404, "Unknown repository handled correctly")

print("\n===== AGENT B LIVE API TEST SUMMARY =====")
print(f"Passed: {passed}/19")
print(f"Failed: {19 - passed}")
