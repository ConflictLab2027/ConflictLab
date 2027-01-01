import json
import urllib.request

from pathlib import Path
from uuid import uuid4

from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import verify_baseline

BASE_URL = "http://127.0.0.1:8000/api"


def post(endpoint, payload):

    request = urllib.request.Request(
        BASE_URL + endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        assert response.status == 201
        return json.load(response)


home = Path.home()

cases = [
    (
        "Local",
        "/repositories/import/local",
        {
            "source_path": str(
                home / "ConflictLab_Sample_Calculator"
            )
        },
    ),
    (
        "ZIP",
        "/repositories/import/zip",
        {
            "zip_path": str(
                home / "ConflictLab_Sample_Calculator.zip"
            )
        },
    ),
    (
        "Git",
        "/repositories/import/git",
        {
            "repository_url":
                "https://github.com/pallets/itsdangerous.git"
        },
    ),
]

passed = 0

for label, endpoint, payload in cases:

    print(f"\n===== {label.upper()} IMPORT =====")

    project = post("/projects", {
        "name": f"Automatic Baseline {label} {uuid4().hex[:6]}",
        "description": "Automatic baseline acceptance test",
    })

    repository = post(endpoint, {
        **payload,
        "project_id": project["id"],
    })

    print("[PASS] Repository imported")
    passed += 1

    baseline = get_baseline(repository["id"])

    assert baseline is not None
    print("[PASS] Baseline automatically stored")
    passed += 1

    assert baseline["commit_id"]
    print("[PASS] Initial Git commit recorded")
    passed += 1

    assert baseline["file_count"] == repository["file_count"]
    print("[PASS] Baseline file count verified")
    passed += 1

    assert baseline["total_bytes"] == repository["total_bytes"]
    print("[PASS] Baseline size verified")
    passed += 1

    result = verify_baseline(
        repository["workspace_path"],
        baseline,
    )

    assert result["integrity_valid"], result
    print("[PASS] Automatic baseline integrity verified")
    passed += 1

print("\n===== AUTOMATIC BASELINE TEST SUMMARY =====")
print(f"Passed: {passed}/18")
print(f"Failed: {18 - passed}")
