"""Capture baselines for existing managed repositories."""

from backend.database import get_connection

from backend.services.baseline_database import (
    initialize_baseline_database,
    save_baseline,
    get_baseline,
)

from backend.services.baseline_service import (
    create_baseline,
    verify_baseline,
)

initialize_baseline_database()

with get_connection() as connection:

    repositories = connection.execute("""
        SELECT r.*, p.name AS project_name
        FROM repositories r
        JOIN projects p ON p.id = r.project_id
    """).fetchall()

passed = 0
failed = 0

for repository in repositories:

    print(f"\nProject: {repository['project_name']}")

    try:

        baseline = get_baseline(repository["id"])

        if baseline is None:

            baseline = create_baseline(
                repository["workspace_path"]
            )

            save_baseline(
                repository["id"],
                baseline,
            )

            print("[PASS] Baseline captured and saved")

        else:

            print("[INFO] Existing baseline retained")

        stored = get_baseline(repository["id"])

        result = verify_baseline(
            repository["workspace_path"],
            stored,
        )

        assert result["integrity_valid"], result

        print(f"Commit: {stored['commit_id']}")
        print(f"SHA-256: {stored['manifest_hash']}")
        print(f"Files: {stored['file_count']}")
        print("[PASS] Baseline integrity verified")

        passed += 1

    except Exception as error:

        failed += 1
        print(f"[FAIL] {error}")
        break

print("\n===== BASELINE CAPTURE SUMMARY =====")
print(f"Repositories: {len(repositories)}")
print(f"Passed: {passed}/{len(repositories)}")
print(f"Failed: {failed}")
