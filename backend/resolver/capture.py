"""Rebuild one finding from the same verified capture used for its source excerpts."""

import json
from pathlib import PurePosixPath
import re

from backend.change_detector.baseline_content_reader import read_baseline_content
from backend.change_detector.structural_service import structural_report
from backend.config import settings
from backend.conflict_detector.engine import detect
from backend.database import get_connection
from backend.resolver.context import AGENTS, digest, prepare, short
from backend.services.baseline_database import get_baseline
from backend.services.file_access_service import is_blocked_name
from backend.services.repository_database import get_repository


class StaleFinding(ValueError):
    pass


def _objective(repo, agent, item):
    # The latest applied edit for the path is the only eligible attribution.
    missing = {"task_id": None, "instruction": None}
    with get_connection() as con:
        rows = con.execute("""
            SELECT t.id, t.instruction, a.manifest_json
            FROM agent_edit_applications a
            JOIN agent_tasks t ON t.id = a.task_id
            JOIN agent_workspaces w ON w.id = t.workspace_id AND t.agent_name = w.agent_name
            WHERE w.repository_id = ? AND w.agent_name = ?
              AND a.status = 'applied' AND t.status = 'completed'
            ORDER BY a.rowid DESC
        """, (repo["id"], agent))
        for row in rows:
            for entry in json.loads(row["manifest_json"]):
                if entry["path"] != item["path"]:
                    continue
                if entry["new_sha256"] != item["agent_sha256"]:
                    return missing
                if item["agent_sha256"] is None and entry["operation"] != "delete":
                    return missing
                return {"task_id": row["id"], "instruction": row["instruction"]}
    return missing


def _tests(repo, baseline, finding):
    stems = {PurePosixPath(finding[a]["path"]).stem for a in AGENTS}
    tokens = set(stems)
    for agent in AGENTS:
        for side in ("before", "after"):
            symbol = finding[agent][side]
            if symbol:
                name = symbol["name"].split("::")[-1].split(".")[-1]
                if name.isidentifier():
                    tokens.add(name)
    if finding["dependency"]:
        tokens.add(finding["dependency"]["target"].split(".")[-1])
    candidates = []
    for entry in baseline["files"]:
        path = PurePosixPath(entry["path"])
        if (path.suffix != ".py" or not (path.stem.startswith("test_") or path.stem.endswith("_test"))
                or any(is_blocked_name(part) for part in path.parts)):
            continue
        match = path.stem.removeprefix("test_").removesuffix("_test") in stems
        candidates.append((not match, entry["path"], entry))
    ranked, skipped = [], max(0, len(candidates) - 6)
    for unrelated, path, entry in sorted(candidates)[:6]:
        if entry["size"] > 65536:
            skipped += 1
            continue
        try:
            lines = read_baseline_content(repo, baseline, path).decode("utf-8-sig").splitlines()
        except (ValueError, OSError):
            skipped += 1
            continue
        hits = []
        for n, line in enumerate(lines):
            matches = len(tokens.intersection(re.findall(r"\w+", line)))
            if matches:
                # A use inside an assertion is stronger evidence than an import.
                bonus = 4 if re.search(r"\bassert\b|\.assert\w+\(", line) else 0
                hits.append((matches + bonus, n))
        score, index = max(hits, default=(0, 0))
        if not score and unrelated:
            continue
        start = max(0, index - 2)
        ranked.append((-(score + 2 * int(not unrelated)), path, {
            "path": path, "sha256": entry["sha256"], "line": start + 1,
            "excerpt": short("\n".join(lines[start:index + 3]), 320)}))
    return [entry for _, _, entry in sorted(ranked)[:3]], skipped + max(0, len(ranked) - 3)


def capture(project_id, finding_id, snapshot):
    report = structural_report(project_id)
    detection = detect(report)
    if detection["status"] != "review" or digest(detection) != snapshot:
        raise StaleFinding()
    finding = next((f for f in detection["findings"] if f["id"] == finding_id), None)
    if not finding:
        raise StaleFinding()
    repo = get_repository(project_id)
    baseline = get_baseline(repo["id"]) if repo else None
    if (not baseline or baseline["manifest_hash"] != report["baseline_hash"]
            or baseline["commit_id"] != report["baseline_commit"]):
        raise StaleFinding()
    sources, tasks, hashes = {}, {}, {}
    names = {finding["subject"]}
    for agent in AGENTS:
        row = finding[agent]
        item = next(x for x in report["agents"][agent]["files"] if x["path"] == row["path"])
        sources[agent] = item["baseline_source"], item["agent_source"]
        hashes[agent] = {key: item[key] for key in ("baseline_sha256", "agent_sha256")}
        tasks[agent] = _objective(repo, agent, item)
        names.add(row["scope"])
        for side in ("before", "after"):
            if row[side]:
                names.add(row[side]["name"])
    edges = [edge for edge in detection["edges"] if edge != finding["dependency"]
             and (edge["source"] in names or edge["target"] in names)]
    tests, skipped = _tests(repo, baseline, finding)
    request = prepare(finding, sources, tasks, edges[:6], tests,
                      settings.model_context, settings.model_max_output)
    request.update(schema="conflictlab.reasoning.v1", project_id=project_id, snapshot=snapshot,
                   baseline_commit=report["baseline_commit"], baseline_hash=report["baseline_hash"],
                   finding=finding, tasks=tasks, files=hashes, model=settings.model_name,
                   temperature=0, skipped_tests=skipped, skipped_edges=max(0, len(edges) - 6))
    request["request_hash"] = digest(request)
    return request
