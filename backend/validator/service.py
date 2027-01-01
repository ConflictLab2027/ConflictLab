"""One fresh validation report for a reviewed, content-addressed M10 candidate."""
from datetime import datetime, timezone
from time import perf_counter

from backend.config import settings
from backend.resolver.context import digest
from backend.validator import docker_runner
from backend.validator.static_checks import compare, protected, VERSIONS, ValidationError


def assess_runtime(runs):
    if set(runs) != set(VERSIONS):
        return False, {}
    base = runs["baseline"]["tests"]
    passed = {test for test, result in base.items() if result == "passed"}
    regressions = {key: sorted(t for t in passed if row["tests"].get(t) != "passed")
                   for key, row in runs.items() if key != "baseline"}
    comparable = bool(passed) and all(
        row["status"] in {"passed", "failed"} and row["exit"] in (0, 1)
        and set(row["tests"]) == set(base) for row in runs.values())
    clean = all(runs[key]["status"] == "passed" and runs[key]["exit"] == 0
                and all(v == "passed" for v in runs[key]["tests"].values())
                for key in ("baseline", "candidate"))
    return comparable and clean, regressions


def _split_criteria(criteria):
    lines = [line.strip() for line in criteria.splitlines() if line.strip()]
    if len(lines) > 12 or any(len(line) > 256 for line in lines):
        raise ValidationError("Use up to 12 criteria of at most 256 characters each.")
    required = [line[7:].strip() for line in lines if line.startswith("pytest ")]
    return "\n".join(line for line in lines if not line.startswith("pytest ")), required


def _outcome(tests, node):
    # Require every parametrization of the selected test. Never pass selectors to the CLI.
    states = [v for k, v in tests.items() if k == node or k.startswith(node + "[")]
    return next((status for status in ("failed", "missing", "skipped") if status in states),
                "passed" if states and all(s == "passed" for s in states) else "missing")


def validate(project_id, review):
    # Keep the report policy importable without initializing the repository logger.
    from backend.validator.capture import capture

    started = perf_counter()
    info, sources = capture(project_id, review)
    return validate_snapshot(project_id, review, info, sources, capture, started)


def validate_snapshot(project_id, review, info, sources, capture, started=None):
    """Apply the same checks to a server-captured M11 review or M12 combination."""
    if started is None:
        started = perf_counter()
    static, required = _split_criteria(review.criteria)
    summaries, checks = compare(sources, static)
    if any(node not in summaries["baseline"]["tests"] for node in required):
        raise ValidationError("Use a test ID shown under Baseline, for example pytest test_sample.py::test_value.")
    issues = list(summaries["candidate"]["issues"])
    for check in checks:
        state = check["states"]["candidate"]
        if state != "match":
            issues.append(check["criterion"] + " · " + state)
    static_ok = not issues
    blockers = []
    if not summaries["baseline"]["test_count"]:
        blockers.append("No baseline tests discovered.")
    if any(row["syntax_errors"] for row in summaries.values()):
        blockers.append("At least one version has a Python syntax or analysis error.")
    if any(protected(path) and sources["baseline"].get(path) != version.get(path)
           for version in sources.values() for path in sources["baseline"].keys() | version.keys()):
        blockers.append("A test module or conftest.py changed. Restore the baseline test suite.")
    enabled = docker_runner.available()
    if not enabled:
        blockers.append("Isolated Docker runner disabled. No runtime tests executed.")
    ready = enabled and static_ok and not blockers
    runs = {}
    if review.run_tests:
        if blockers or not static_ok:
            raise ValidationError("Resolve validation blockers before requesting runtime tests.")
        runs = docker_runner.run(sources, settings.test_timeout)
        # Do not issue a passing report if files changed during a long test run.
        _, current = capture(project_id, review)
        if current != sources:
            raise ValidationError("Validation inputs changed. Prepare a fresh review.")
    elif enabled:
        blockers.append("Runtime tests have not been requested.")
    passed, regressions = assess_runtime(runs)
    for node in required:
        states = {k: _outcome(runs[k]["tests"], node) if k in runs else "not run"
                  for k in VERSIONS}
        checks.append({"criterion": "pytest " + node, "states": states,
                       "regression": states["baseline"] == "passed" and states["candidate"] != "passed"})
        if runs and any(states[k] != "passed" for k in ("baseline", "candidate")):
            issues.append("Required test did not pass on both baseline and candidate · " + node)
    if runs and not passed:
        issues.append("Required tests failed or could not be compared.")
        issues.extend("Regression · " + name for name in regressions.get("candidate", [])[:10])
    status = "failed" if issues else "blocked" if blockers or not passed else "passed"
    feedback = "\n".join(issues)[:1100]
    result = {
        "schema": "conflictlab.validation.v1", "project_id": project_id,
        "candidate_id": review.candidate_id, "plan_hash": info["plan_hash"],
        "snapshot": info["snapshot"], "baseline_commit": info["baseline_commit"],
        "baseline_hash": info["baseline_hash"], "at": datetime.now(timezone.utc).isoformat(),
        "versions": summaries, "checks": checks, "status": status,
        "static_passed": static_ok, "blockers": blockers, "feedback": feedback,
        "runtime": {"enabled": enabled, "ready": ready, "timeout": settings.test_timeout,
                    "results": runs, "regressions": regressions,
                    "image": docker_runner.IMAGE_ID if runs else None},
        "merge_eligible": status == "passed", "seconds": round(perf_counter() - started, 4),
    }
    result["report_hash"] = digest(result)
    return result
