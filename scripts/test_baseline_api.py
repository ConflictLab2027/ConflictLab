import json
import urllib.request
import urllib.error

from backend.database import get_connection
from backend.services.baseline_database import get_baseline

BASE_URL = "http://127.0.0.1:8000/api/repositories"


def get(endpoint):

    with urllib.request.urlopen(
        BASE_URL + endpoint,
        timeout=60,
    ) as response:

        assert response.status == 200
        return json.load(response)


with get_connection() as connection:

    repositories = connection.execute("""
        SELECT r.*, p.name AS project_name
        FROM repositories r
        JOIN projects p ON p.id = r.project_id
    """).fetchall()

passed = 0

for repository in repositories:

    project_id = repository["project_id"]

    print(f"\nProject: {repository['project_name']}")

    stored = get_baseline(repository["id"])

    details = get(f"/project/{project_id}/baseline")

    assert details["status"] == "captured"
    print("[PASS] Baseline details available")
    passed += 1

    assert details["commit_id"] == stored["commit_id"]
    print("[PASS] Commit identifier verified")
    passed += 1

    assert details["manifest_hash"] == stored["manifest_hash"]
    print("[PASS] SHA-256 manifest verified")
    passed += 1

    assert details["file_count"] == stored["file_count"]
    print("[PASS] Baseline file count verified")
    passed += 1

    result = get(f"/project/{project_id}/baseline/verify")

    assert result["integrity_valid"] is True
    print("[PASS] Live baseline integrity verified")
    passed += 1

    assert result["status"] == "verified"
    print("[PASS] Verification status correct")
    passed += 1

    assert not any([
        result["added_files"],
        result["deleted_files"],
        result["modified_files"],
    ])
    print("[PASS] No unexpected source changes")
    passed += 1

for endpoint in [
    "/project/999999999/baseline",
    "/project/999999999/baseline/verify",
]:

    try:
        get(endpoint)

    except urllib.error.HTTPError as error:
        assert error.code == 404
        print("[PASS] Missing repository handled correctly")
        passed += 1

    else:
        raise AssertionError("Expected HTTP 404")

expected = len(repositories) * 7 + 2

print("\n===== BASELINE API TEST SUMMARY =====")
print(f"Repositories: {len(repositories)}")
print(f"Passed: {passed}/{expected}")
print(f"Failed: {expected - passed}")
