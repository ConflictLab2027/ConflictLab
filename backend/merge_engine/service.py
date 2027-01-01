"""M12 service. Only server-controlled destinations and fresh validation are accepted."""
import re

from backend.config import settings
from backend.agents.recovery_guard import ensure_mutations_allowed
from backend.merge_engine import journal
from backend.merge_engine.planning import assess, prepare
from backend.resolver.capture import StaleFinding
from backend.resolver.context import digest
from backend.services.agent_commit_service import COMMIT_LOCK
from backend.services.baseline_database import get_baseline
from backend.services.repository_database import get_repository
from backend.services.repository_service import is_link
from backend.validator.static_checks import ValidationError

# Activation is separate from validation. Only disposable fixtures opt in.
INTEGRATION_ENABLED = False


def _scope(project_id):
    repo = get_repository(project_id)
    if not repo or not re.fullmatch(r"[a-f0-9]{32}", repo["id"]):
        raise ValidationError("No registered project repository.")
    if not INTEGRATION_ENABLED:
        return None, []
    directory = settings.workspaces_dir / "integration"
    if not directory.is_absolute() or any(is_link(p) for p in directory.parents) or (
            directory.exists() and (is_link(directory) or not directory.is_dir())):
        raise ValidationError("Invalid integration storage.")
    root = directory / repo["id"]
    if root.is_symlink() or (root.exists() and is_link(root)):
        raise ValidationError("Invalid integration directory.")
    entries = journal.history(root)
    baseline = get_baseline(repo["id"])
    if not baseline or any(r["repository"] != repo["id"] or r["project_id"] != project_id
                           or r["baseline_hash"] != baseline["manifest_hash"]
                           or r["baseline_commit"] != baseline["commit_id"] for r in entries):
        raise StaleFinding()
    return root, entries


def history(project_id):
    with COMMIT_LOCK:
        root, entries = _scope(project_id)
        return {"enabled":root is not None, "head":journal.head(entries), "events":entries}


def preview(project_id, selection):
    with COMMIT_LOCK:
        plan, versions, _ = prepare(project_id, selection)
        state = history(project_id)
        validation = assess(plan, versions, selection)
        return {"plan":plan, "validation":validation, "history":state}


def _target(project_id, expected):
    ensure_mutations_allowed()
    root, entries = _scope(project_id)
    if root is None:
        raise ValidationError("Integration writes are disabled.")
    if journal.head(entries) != expected:
        raise StaleFinding()
    return root, entries


def decide(project_id, request):
    if not request.confirmed:
        raise ValidationError("Explicit confirmation required.")
    accepting = request.decision == "accept"
    with COMMIT_LOCK:
        root, entries = _target(project_id, request.head)
        if entries and entries[0]["action"] == "accepted":
            raise ValidationError("Roll back the current integration before replacing it.")
        plan, sources, raw = prepare(project_id, request.selection)
        if plan["plan_hash"] != request.plan_hash or plan["repository"] != root.name:
            raise StaleFinding()
    report = assess(plan, sources, request.selection, runtime=accepting)
    if accepting and (report["status"] != "passed" or not report["merge_eligible"]):
        return {"action":"blocked", "validation":report, "committed":False}
    with COMMIT_LOCK:
        target, _ = _target(project_id, request.head)
        current, _, verified = prepare(project_id, request.selection)
        if current != plan or raw != verified or root != target:
            raise StaleFinding()
        if report["report_hash"] != digest({k:v for k,v in report.items() if k!="report_hash"}):
            raise ValidationError("Validation report changed.")
        root.parent.mkdir(exist_ok=True)
        if is_link(root.parent):
            raise ValidationError("Unsafe integration storage.")
        commit = journal.record(root, plan, raw, request.head, accepting, report)
        return {"action":"accepted" if accepting else "rejected", "commit":commit,
                "validation":report, "committed":True}


def rollback(project_id, request):
    if not request.confirmed:
        raise ValidationError("Explicit rollback confirmation required.")
    with COMMIT_LOCK:
        root, _ = _target(project_id, request.head)
        return {"action":"rollback", "commit":journal.rollback(root, request.head)}


def export(project_id, expected):
    with COMMIT_LOCK:
        root, _ = _target(project_id, expected)
        return journal.export(root, expected)
