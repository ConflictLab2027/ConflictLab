"""Bounded, baseline-relative reports for two registered Python workspaces."""

import json
from pathlib import PurePosixPath

from backend.ast_engine.analysis import MAX_BYTES, AnalysisLimit, analyze_source
from backend.ast_engine.workspace import SUFFIXES
from backend.change_detector.agent_content_reader import read_agent_content
from backend.change_detector.baseline_comparator import prepare_comparison
from backend.change_detector.baseline_content_reader import read_baseline_content
from backend.change_detector.structural import compare_trees, mark_identical
from backend.change_detector.workspace_scanner import scan_agent_workspace
from backend.config import settings
from backend.services.agent_commit_service import COMMIT_LOCK
from backend.services.baseline_database import get_baseline
from backend.services.file_access_service import is_blocked_name, resolve_workspace
from backend.services.repository_database import get_repository
from backend.services.workspace_database import get_agent_workspace

MAX_PATHS = 64
MAX_INPUT = 2 * 1024 * 1024
MAX_OUTPUT = 6 * 1024 * 1024
AGENTS = ("agent_a", "agent_b")


def _eligible(path):
    relative = PurePosixPath(path)
    return (relative.suffix.lower() in SUFFIXES and
            not any(is_blocked_name(part) for part in relative.parts))


def _capture(project_id, repository, baseline, agent):
    """Under COMMIT_LOCK, retain only changed agent bytes matched to scan hashes."""
    workspace = get_agent_workspace(repository["id"], agent)
    if not workspace or not (settings.workspaces_dir / agent).is_dir():
        raise ValueError("Workspace unavailable.")
    if (workspace["status"] != "ready" or workspace["baseline_commit"] != baseline["commit_id"]
            or workspace["baseline_hash"] != baseline["manifest_hash"]):
        raise ValueError("Workspace does not match baseline.")
    scanned = scan_agent_workspace(workspace, include_file=_eligible)
    expected, current = prepare_comparison(baseline, scanned)
    paths = sorted(path for path in expected.keys() | current.keys()
                   if _eligible(path) and expected.get(path) != current.get(path))
    captured = []
    remaining = MAX_INPUT
    for path in paths[:MAX_PATHS]:
        old, new = expected.get(path), current.get(path)
        sizes = [item["size"] for item in (old, new) if item]
        item = {"path": path, "baseline_sha256": old and old["sha256"],
                "agent_sha256": new and new["sha256"], "records": []}
        captured.append(item)
        if max(sizes) > MAX_BYTES or sum(sizes) > remaining:
            item.update(status="skipped", reason="File or scan byte limit reached.")
            continue
        remaining -= sum(sizes)
        if new:
            item["content"] = read_agent_content(project_id, agent, path, new["sha256"])
    return {"files": captured, "omitted": len(paths) - len(captured), "error": None}


def _parse(data, path):
    if data is None:
        return None
    return analyze_source(data.decode("utf-8-sig"), path)


def _analyze(item, repo, baseline, cache, include_formatting):
    path = item["path"]
    content = item.pop("content", None)
    if item.get("status") == "skipped":
        return
    try:
        if item["baseline_sha256"] and path not in cache:
            cache[path] = read_baseline_content(repo, baseline, path)
        before = _parse(cache.get(path), path)
        after = _parse(content, path)
        for side, tree in (("Baseline", before), ("Agent", after)):
            if tree and tree["status"] == "invalid":
                line = tree["error"]["line"]
                item.update(status="invalid", reason=side + " syntax error" +
                            (f" on line {line}." if line else "."))
                return
        records = compare_trees(before, after)
        if not records:
            item["status"] = "unchanged_ast"
            if include_formatting:
                item.update(baseline_source=before["source"], agent_source=after["source"])
            return
        item.update(status="changed", records=records,
                    baseline_source=before and before["source"],
                    agent_source=after and after["source"])
    except UnicodeDecodeError:
        item.update(status="skipped", reason="UTF-8 source required.")
    except AnalysisLimit as exc:
        item.update(status="skipped", reason=str(exc))
    except (OSError, ValueError):
        item.update(status="skipped", reason="Unable to verify or compare baseline content.")


def structural_report(project_id, *, include_formatting=False):
    with COMMIT_LOCK:
        repo = get_repository(project_id)
        baseline = get_baseline(repo["id"]) if repo else None
        if not baseline:
            raise LookupError("No registered baseline.")
        resolve_workspace(project_id, "original")
        # Verify the complete manifest, including unchanged files, before any comparison.
        prepare_comparison(baseline, {"files": []})
        agents = {}
        for agent in AGENTS:
            try:
                agents[agent] = _capture(project_id, repo, baseline, agent)
            except (OSError, ValueError):
                agents[agent] = {"files": [], "omitted": 0,
                                 "error": "Workspace unavailable, unsafe or out of sync."}

    cache = {}
    partial = False
    by_path = {}
    for agent, result in agents.items():
        remaining = MAX_OUTPUT
        partial |= bool(result["error"] or result["omitted"])
        for item in result["files"]:
            _analyze(item, repo, baseline, cache, include_formatting)
            cost = len(json.dumps(item, ensure_ascii=False).encode())
            if cost > remaining:
                item.pop("baseline_source", None)
                item.pop("agent_source", None)
                item.update(status="skipped", records=[], reason="Report size limit reached.")
            else:
                remaining -= cost
            partial |= item["status"] in ("invalid", "skipped")
            if item["records"]:
                by_path.setdefault(item["path"], {})[agent] = item["records"]
    identical = sum(mark_identical(pair["agent_a"], pair["agent_b"])
                    for pair in by_path.values() if len(pair) == 2)
    return {"schema": "conflictlab.structural.v1", "project_id": project_id,
            "baseline_commit": baseline["commit_id"], "baseline_hash": baseline["manifest_hash"],
            "agents": agents, "identical_pairs": identical, "partial": partial}
