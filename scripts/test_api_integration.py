
import json
import urllib.request
import urllib.error
import uuid

BASE_URL = "http://127.0.0.1:8000"

passed = 0
failed = 0

project_id = None
experiment_id = None


def request(path, method="GET", payload=None):

    body = (
        json.dumps(payload).encode("utf-8")
        if payload is not None
        else None
    )

    req = urllib.request.Request(
        BASE_URL + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"}
    )

    try:

        with urllib.request.urlopen(
            req, timeout=20
        ) as response:

            raw = response.read()

            return (
                response.status,
                json.loads(raw) if raw else None
            )

    except urllib.error.HTTPError as error:

        raw = error.read()

        try:
            data = json.loads(raw)
        except Exception:
            data = raw.decode(errors="replace")

        return error.code, data


def check(name, condition):

    global passed, failed

    if condition:

        passed += 1
        print("[PASS]", name)

    else:

        failed += 1
        print("[FAIL]", name)


print("=" * 60)
print("CONFLICT LAB - API INTEGRATION TEST")
print("=" * 60)

try:

    # Basic connectivity

    status, data = request("/health")

    check("Backend health endpoint", status == 200)

    status, data = request("/api/info")

    check("Application information", status == 200)

    status, data = request("/openapi.json")

    check("OpenAPI specification", status == 200)

    # Dashboard

    status, data = request("/api/dashboard")

    check("Dashboard endpoint", status == 200)

    check(
        "Dashboard project statistics",
        isinstance(data, dict)
        and "total_projects" in data
    )

    check(
        "Dashboard experiment statistics",
        isinstance(data, dict)
        and "total_experiments" in data
    )

    # System monitoring

    status, data = request("/api/system/health")

    check("System health endpoint", status == 200)

    if status == 200:

        check(
            "SQLite operational",
            data.get("database") == "Operational"
        )

        check("CPU metrics available", "cpu" in data)

        check("RAM metrics available", "memory" in data)

        check("GPU monitoring available", "gpu" in data)

        check(
            "Ollama monitoring available",
            "ollama" in data
        )

    # Project creation

    name = "Integration Test " + uuid.uuid4().hex[:8]

    payload = {
        "name": name,
        "description": "Temporary integration test",
        "language": "Python",
        "agents": 2
    }

    status, data = request(
        "/api/projects", "POST", payload
    )

    check(
        "Project creation",
        status in (200, 201)
        and isinstance(data, dict)
        and "id" in data
    )

    if status not in (200, 201):

        raise RuntimeError(
            "Cannot continue project tests: " + str(data)
        )

    project_id = data["id"]

    status, data = request(
        f"/api/projects/{project_id}"
    )

    check(
        "Project retrieval",
        status == 200 and data.get("name") == name
    )

    status, data = request("/api/projects")

    check(
        "Project appears in list",
        status == 200
        and any(
            p["id"] == project_id for p in data
        )
    )

    status, data = request(
        "/api/projects", "POST", payload
    )

    check("Duplicate project protection", status == 409)

    status, data = request(
        f"/api/projects/{project_id}",
        "PUT",
        {
            "name": name + " Updated",
            "description": "Updated integration test"
        }
    )

    check("Project update", status == 200)

    status, data = request(
        f"/api/projects/{project_id}"
    )

    check(
        "Project update persisted",
        status == 200
        and data.get("name") == name + " Updated"
    )

    # Experiment persistence

    status, data = request(
        "/api/experiments",
        "POST",
        {
            "project_id": project_id,
            "name": "Integration Test Experiment"
        }
    )

    check(
        "Experiment creation",
        status == 201
        and "id" in data
    )

    if status != 201:

        raise RuntimeError(
            "Cannot continue experiment tests: " + str(data)
        )

    experiment_id = data["id"]

    check(
        "Initial experiment status",
        data.get("status") == "pending"
    )

    status, data = request(
        f"/api/experiments/{experiment_id}"
    )

    check("Experiment retrieval", status == 200)

    status, data = request(
        f"/api/experiments?project_id={project_id}"
    )

    check(
        "Experiment filtering",
        status == 200
        and any(
            e["id"] == experiment_id for e in data
        )
    )

    # Referential integrity

    status, data = request(
        f"/api/projects/{project_id}",
        "DELETE"
    )

    check(
        "Project deletion protection",
        status == 409
    )

    # Activity logs

    status, data = request("/api/activity?limit=100")

    check("Activity API", status == 200)

    check(
        "Project creation recorded",
        status == 200
        and any(
            event.get("project_id") == project_id
            and event.get("action") == "PROJECT_CREATED"
            for event in data
        )
    )

    check(
        "Experiment creation recorded",
        status == 200
        and any(
            event.get("project_id") == project_id
            and event.get("action") == "EXPERIMENT_CREATED"
            for event in data
        )
    )

    # Cleanup and deletion tests

    status, data = request(
        f"/api/experiments/{experiment_id}",
        "DELETE"
    )

    check(
        "Experiment deletion",
        status in (200, 204)
    )

    if status in (200, 204):
        experiment_id = None

    status, data = request(
        f"/api/projects/{project_id}",
        "DELETE"
    )

    check(
        "Project deletion",
        status in (200, 204)
    )

    if status in (200, 204):

        deleted_id = project_id
        project_id = None

        status, data = request(
            f"/api/projects/{deleted_id}"
        )

        check(
            "Deleted project returns 404",
            status == 404
        )

except Exception as error:

    failed += 1

    print("[ERROR]", error)

finally:

    # Remove temporary records if a test failed

    if experiment_id is not None:

        try:
            request(
                f"/api/experiments/{experiment_id}",
                "DELETE"
            )
        except Exception:
            print("[WARNING] Experiment cleanup failed.")

    if project_id is not None:

        try:
            request(
                f"/api/projects/{project_id}",
                "DELETE"
            )
        except Exception:
            print("[WARNING] Project cleanup failed.")


print("=" * 60)
print("PASSED:", passed)
print("FAILED:", failed)
print("TOTAL :", passed + failed)
print("=" * 60)

if failed:
    print("RESULT: INTEGRATION TEST FAILED")
    raise SystemExit(1)

print("RESULT: ALL INTEGRATION TESTS PASSED")
