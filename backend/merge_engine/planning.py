"""Read-only M12 planning from verified versions. Never trust an imported test report."""
from difflib import unified_diff
import hashlib
from pathlib import PurePosixPath
from types import SimpleNamespace

from backend.agents.edit_parser import validate_relative_path
from backend.agents.recovery_guard import ensure_mutations_allowed
from backend.change_detector.agent_content_reader import read_agent_content
from backend.change_detector.baseline_content_reader import read_baseline_content
from backend.change_detector.structural_service import structural_report
from backend.change_detector.workspace_scanner import scan_agent_workspace
from backend.conflict_detector.engine import detect
from backend.resolver.capture import StaleFinding
from backend.resolver.context import digest
from backend.resolver.patches import AGENTS, _parts
from backend.services.agent_commit_service import COMMIT_LOCK
from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import verify_baseline
from backend.services.repository_database import get_repository
from backend.services.workspace_database import get_agent_workspace
from backend.validator.capture import capture
from backend.validator.service import validate_snapshot
from backend.validator.static_checks import ValidationError

MAX_FILES = 128
MAX_TOTAL = 8 * 1024 * 1024


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return digest([(name, checksum(data)) for name, data in sorted(files.items())])


def safe_names(paths):
    if len(paths) > MAX_FILES:
        raise ValidationError("Merge limited to 128 files.")
    seen = {}
    for path in paths:
        validate_relative_path(path)
        parts = PurePosixPath(path).parts
        if len(path) > 400 or len(parts) > 32:
            raise ValidationError("Unsupported merge path length.")
        for i in range(1, len(parts)+1):
            prefix = "/".join(parts[:i])
            identity = prefix, i == len(parts)
            if seen.setdefault(prefix.casefold(), identity) != identity:
                raise ValidationError("Ambiguous directory, filename or case.")


def independent(base, a, b):
    result = {}
    for path in sorted(base.keys() | a.keys() | b.keys()):
        original, left, right = (v.get(path) for v in (base, a, b))
        if left == right or right == original:
            text = left
        elif left == original:
            text = right
        elif None in (original, left, right):
            raise ValidationError("Competing addition or deletion needs review.")
        else:
            text = "".join(_parts(path, original, left, right, []))
        if text is not None:
            if any(line.lstrip().startswith(("<<<<<<<", "=======", ">>>>>>>"))
                   for line in text.splitlines()):
                raise ValidationError("Unresolved markers in combined version.")
            result[path] = text
    return result


def _read_versions(repo, baseline):
    if (len(baseline["files"]) > MAX_FILES or baseline["total_bytes"] > MAX_TOTAL
            or not verify_baseline(repo["workspace_path"], baseline)["integrity_valid"]):
        raise ValidationError("Baseline changed or exceeds merge limits.")
    safe_names([item["path"] for item in baseline["files"]])
    base = {item["path"]: read_baseline_content(repo, baseline, item["path"])
            for item in baseline["files"]}
    raw = {"baseline": base}
    for agent in AGENTS:
        workspace = get_agent_workspace(repo["id"], agent)
        current = scan_agent_workspace(workspace)
        safe_names([item["path"] for item in current["files"]])
        if current["total_bytes"] > MAX_TOTAL:
            raise ValidationError("Agent version exceeds merge size limit.")
        files = raw[agent] = {}
        for item in current["files"]:
            path = item["path"]
            if path in base and checksum(base[path]) == item["sha256"]:
                files[path] = base[path]
            else:
                files[path] = read_agent_content(repo["project_id"], agent, path, item["sha256"])
    return raw


def _python(files):
    output = {}
    for path, data in files.items():
        if path.lower().endswith((".py", ".pyi")):
            if len(data) > 256 * 1024 or data.startswith(b"\xef\xbb\xbf"):
                raise ValidationError("Merge requires UTF-8 Python without BOM, up to 256 KiB per file.")
            output[path] = data.decode("utf-8")
    if len(output) > 64 or sum(len(s.encode()) for s in output.values()) > 4*1024*1024:
        raise ValidationError("Python version exceeds validation limits.")
    return output


def prepare(project_id, selection):
    with COMMIT_LOCK:
        ensure_mutations_allowed()
        repo = get_repository(project_id)
        baseline = get_baseline(repo["id"]) if repo else None
        if not baseline:
            raise LookupError("Missing baseline.")
        raw = _read_versions(repo, baseline)
        base = raw["baseline"]
        versions = {name: _python(files) for name, files in raw.items()}
        for agent in AGENTS:
            paths = base.keys() | raw[agent].keys()
            if any(path not in versions["baseline"] and path not in versions[agent]
                   and base.get(path) != raw[agent].get(path) for path in paths):
                raise ValidationError("Non-Python changes require separate review.")
        if selection.review is not None:
            review = selection.review
            if review.criteria and review.criteria != selection.criteria:
                raise ValidationError("Retain the reviewed task criteria.")
            if not review.confirmed or review.run_tests:
                raise ValidationError("Supply only a confirmed candidate for revalidation.")
            info, reviewed = capture(project_id, review)
            if any(reviewed[name] != versions[name] for name in versions):
                raise StaleFinding()
            versions["candidate"] = reviewed["candidate"]
            mode = "resolution"
        else:
            report = structural_report(project_id, include_formatting=True)
            detection = detect(report)
            if report["partial"] or detection["status"] != "clear":
                raise ValidationError("Conflicts or incomplete scan. Review in Resolution Studio first.")
            for name in AGENTS:
                expected = {path:checksum(raw[name][path]) if path in raw[name] else None
                            for path in versions[name].keys() | versions["baseline"].keys()
                            if raw[name].get(path) != base.get(path)}
                if expected != {e["path"]:e["agent_sha256"] for e in report["agents"][name]["files"]}:
                    raise StaleFinding()
            versions["candidate"] = independent(versions["baseline"], versions["agent_a"], versions["agent_b"])
            mode = "independent"
            info = {"snapshot":digest(detection), "baseline_commit":report["baseline_commit"],
                    "baseline_hash":report["baseline_hash"]}
        if (info["baseline_commit"] != baseline["commit_id"] or
                info["baseline_hash"] != baseline["manifest_hash"]):
            raise StaleFinding()
        combined = {k:v for k,v in base.items() if k not in versions["baseline"]}
        combined.update({path:text.encode() for path,text in versions["candidate"].items()})
        safe_names(combined)
        if _python(combined) != versions["candidate"] or sum(map(len,combined.values())) > MAX_TOTAL:
            raise ValidationError("Invalid combined version or size limit exceeded.")
        raw["candidate"] = combined
        changed = []
        for path in sorted(base.keys() | combined.keys()):
            if base.get(path) == combined.get(path):
                continue
            old = versions["baseline"].get(path, "")
            new = versions["candidate"].get(path, "")
            diff = "".join(unified_diff(old.splitlines(True), new.splitlines(True),
                                        fromfile="baseline/"+path, tofile="combined/"+path))
            changed.append({"path":path, "operation":"add" if path not in base else
                            "delete" if path not in combined else "modify", "diff":diff,
                            "sha256":checksum(combined[path]) if path in combined else None})
        if not changed:
            raise ValidationError("No changes to integrate.")
        plan = {"project_id": project_id, "repository":repo["id"], "mode":mode,
                "baseline_commit":info["baseline_commit"], "baseline_hash":info["baseline_hash"],
                "snapshot":info["snapshot"], "criteria":selection.criteria,
                "versions":{name:manifest(files) for name,files in raw.items()},
                "candidate_id":selection.review.candidate_id if selection.review else manifest(combined),
                "files":len(combined), "changes":changed}
        plan["plan_hash"] = digest(plan)
        return plan, versions, raw


def assess(plan, versions, selection, runtime=False):
    def fresh(project_id, _):
        current, sources, _raw = prepare(project_id, selection)
        if current["plan_hash"] != plan["plan_hash"]:
            raise StaleFinding()
        return current, sources

    request = SimpleNamespace(candidate_id=plan["candidate_id"], criteria=selection.criteria,
                              run_tests=runtime)
    return validate_snapshot(plan["project_id"], request, plan, versions, fresh)
