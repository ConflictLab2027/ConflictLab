"""Materialize only verified Python text. No filesystem paths come from a review."""
from pathlib import PurePosixPath

from backend.ast_engine.analysis import MAX_BYTES
from backend.agents.edit_parser import validate_relative_path
from backend.change_detector.baseline_content_reader import read_baseline_content
from backend.resolver.capture import StaleFinding
from backend.resolver.patches import AGENTS, stage
from backend.resolver.resolution import prepare_capture
from backend.services.file_access_service import is_blocked_name
from backend.validator.static_checks import ValidationError


def capture(project_id, review):
    info, plan, report, repo, baseline = prepare_capture(
        project_id, review.snapshot, review.feedback, review.plan_hash)
    candidate = stage(plan, review.patch)
    if candidate["candidate_id"] != review.candidate_id:
        raise StaleFinding()
    entries = [f for f in baseline["files"]
               if PurePosixPath(f["path"]).suffix.lower() in {".py", ".pyi"}]
    paths = set(plan["files"]) | {entry["path"] for entry in entries}
    if (len(paths) > 64 or len({path.casefold() for path in paths}) != len(paths)
            or sum(e["size"] for e in entries) > 2 * 1024 * 1024
            or any(e["size"] > MAX_BYTES for e in entries)):
        raise ValidationError("Python snapshot exceeds validation limits or contains ambiguous paths.")
    for path in paths:
        validate_relative_path(path)
        if any(is_blocked_name(part) for part in PurePosixPath(path).parts):
            raise ValidationError("Restricted path in the Python snapshot.")
    original = {}
    for entry in entries:
        path = entry["path"]
        if path in plan["files"]:
            source = plan["files"][path]["original"]
            if source is None:
                raise StaleFinding()
        else:
            source = read_baseline_content(repo, baseline, path).decode("utf-8-sig")
        original[path] = source
    sources = {"baseline": original}
    for agent in AGENTS:
        version = sources[agent] = original.copy()
        for item in report["agents"][agent]["files"]:
            if item["agent_source"] is None:
                version.pop(item["path"], None)
            else:
                version[item["path"]] = item["agent_source"]
    resolved = sources["candidate"] = original.copy()
    for item in candidate["files"]:
        if item["resolved"] is None:
            resolved.pop(item["path"], None)
        else:
            resolved[item["path"]] = item["resolved"]
    if any(sum(len(v.encode()) for v in version.values()) > 4 * 1024 * 1024
           for version in sources.values()):
        raise ValidationError("One or more Python versions exceed 4 MiB.")
    return info, sources
