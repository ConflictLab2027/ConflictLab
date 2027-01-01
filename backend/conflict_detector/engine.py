"""Deterministic conflict candidates over one complete M07 capture."""

from collections import Counter
import hashlib
import json

from backend.ast_engine.analysis import AnalysisLimit
from backend.conflict_detector.dependencies import inspect_version, qualified

AGENTS = ("agent_a", "agent_b")
RULES = {
    "C01": ("Function overlap", "medium", "Both agents changed the same function differently."),
    "C02": ("Method overlap", "medium", "Both agents changed the same method differently."),
    "C03": ("Delete–modify", "high", "One agent removed a symbol the other edited."),
    "C04": ("Incompatible additions", "high", "Different new definitions claim the same name."),
    "C05": ("Signature conflict", "high", "The agents propose different parameter or return contracts."),
    "C06": ("Dependency conflict", "high", "One edit uses a name the other agent removed or whose interface changed. Check whether this use is still valid."),
    "C07": ("Import conflict", "high", "The agents changed the same local import binding differently."),
    "C08": ("Variable conflict", "medium", "The agents changed the same assignment target differently."),
    "C09": ("Rename and reference", "medium", "A possible rename overlaps another edit or use of the previous name."),
    "C10": ("Class structure", "high", "Both agents changed the same class header differently."),
    "C11": ("File conflict", "high", "File presence or the same module-level statement diverged."),
    "C12": ("Potential behavioral conflict", "low", "An edited consumer depends on another edited implementation. Review their behavior together."),
}
MAX_FINDINGS = 1000
MAX_EDGES = 10000
MAX_REPORT = 6 * 1024 * 1024
DEFS = {"class", "function", "method"}


def _name(row):
    return (row["before"] or row["after"])["name"]


def _evidence(path, row):
    return {"path": path, "kind": row["kind"], "change": row["change"],
            "scope": row["scope"], "before": row["before"], "after": row["after"]}


def _index(item):
    path, rows = item["path"], item["records"]
    old, old_imports, _, calls, original_targets = inspect_version(path, item["baseline_source"], [])
    new, new_imports, edges, _, current_targets = inspect_version(path, item["agent_source"], rows)
    edits, providers, imports = {}, {}, {}
    for row in rows:
        if row["identical"]:
            continue
        kind, action, label = row["kind"], row["change"], _name(row)
        if kind in DEFS:
            edits["definition", label] = row
            header_changed = old.get(label) != new.get(label)
            if kind == "class" and header_changed:
                edits["header", label] = new.get(label)
            if action != "added" and (kind != "class" or header_changed):
                providers[qualified(label)] = row
        elif kind == "signature":
            edits["signature", label] = row
        elif kind == "variable":
            span = (row["before"] or row["after"])["span"]
            targets = original_targets if row["before"] else current_targets
            for target in targets[span["line"], span["column"]]:
                name = row["scope"] + ("" if row["scope"].endswith("::") else ".") + target
                edits["variable", name] = row
                if action != "added":
                    providers[qualified(name)] = row
        elif kind == "import":
            for side in ("before", "after"):
                if row[side]:
                    span = row[side]["span"]
                    imports[side, (span["line"], span["column"])] = row
        elif kind == "call" and row["before"]:
            span = row["before"]["span"]
            if (span["line"], span["column"]) in calls:
                edits["statement", f"{path}:{span['line']}:{span['column']}"] = row
        elif kind == "module" and action == "modified":
            edits["statement", path] = row
        elif kind == "statement" and row["before"]:
            span = row["before"]["span"]
            edits["statement", f"{path}:{span['line']}:{span['column']}"] = row
    for key in sorted(old_imports.keys() | new_imports.keys()):
        a, line_a = old_imports.get(key, (None, None))
        b, line_b = new_imports.get(key, (None, None))
        row = imports.get(("after", line_b)) or imports.get(("before", line_a))
        if a != b and row:
            label = key[0] + ("" if key[0].endswith("::") else ".") + key[1]
            edits["import", label] = (row, b)
    for (kind, label), row in edits.items():
        if kind == "signature":
            providers[qualified(label)] = row
    return edits, providers, edges


def _direct(a, b):
    if "possible_rename" in (a["change"], b["change"]):
        return "C09"
    if "deleted" in (a["change"], b["change"]):
        return "C03"
    if a["change"] == b["change"] == "added":
        return "C04"
    if "class" in (a["kind"], b["kind"]):
        return "C10"
    return "C02" if a["kind"] == "method" else "C01"


def _file_row(item):
    return next((row for row in item["records"] if row["kind"] == "module"), item["records"][0])


def _compare_file(path, left, right, a, b, emit):
    if left["agent_sha256"] == right["agent_sha256"]:
        return
    if left["agent_source"] is None or right["agent_source"] is None or left["baseline_source"] is None:
        x, y = _file_row(left), _file_row(right)
        if not (x["identical"] and y["identical"]):
            emit("C11", path, path, x, path, y)
        return
    # Python assignments, definitions and import aliases share a namespace.
    def introduced(edits):
        names = {}
        for (kind, label), entry in edits.items():
            if kind not in ("definition", "variable", "import"):
                continue
            row = entry[0] if kind == "import" else entry
            if row["change"] == "added":
                names[label] = (kind, row)
        return names

    first, second = introduced(a), introduced(b)
    for label in sorted(first.keys() & second.keys()):
        if first[label][0] != second[label][0]:
            emit("C04", label, path, first[label][1], path, second[label][1])
    for kind, label in sorted(a.keys() & b.keys()):
        if kind == "header":
            continue
        x, y = a[kind, label], b[kind, label]
        if kind == "import":
            if x[1] != y[1]:
                emit("C07", label, path, x[0], path, y[0])
            continue
        if kind == "definition":
            if ("signature", label) in a and ("signature", label) in b:
                continue
            code = _direct(x, y)
            if code == "C10":
                # A class fingerprint includes every method. Independent method
                # edits alone are not competing changes to the class header.
                header = ("header", label)
                if header not in a or header not in b or a[header] == b[header]:
                    continue
        else:
            code = {"signature": "C05", "variable": "C08", "statement": "C11"}[kind]
            if kind == "variable" and "deleted" in (x["change"], y["change"]):
                code = "C03"
        emit(code, label, path, x, path, y)


def detect(report):
    """Never certify a partial input. Findings are candidates, not merge decisions."""
    output = {"schema": "conflictlab.conflicts.v1", "project_id": report["project_id"],
              "baseline_commit": report["baseline_commit"], "baseline_hash": report["baseline_hash"],
              "identical_pairs": report["identical_pairs"], "issues": [], "findings": [],
              "edges": [], "status": "incomplete", "severity_counts": {}, "files": {}}
    files, issues = {}, output["issues"]
    for agent in AGENTS:
        group = report["agents"][agent]
        if group["error"]:
            issues.append({"agent": agent, "reason": group["error"]})
        if group["omitted"]:
            issues.append({"agent": agent, "reason": f"{group['omitted']} files omitted."})
        files[agent] = {}
        for item in group["files"]:
            if item["status"] == "changed":
                files[agent][item["path"]] = item
            elif item["status"] != "unchanged_ast":
                issues.append({"agent": agent, "path": item["path"], "reason": item["reason"]})
        output["files"][agent] = [{key: item[key] for key in
                                    ("path", "status", "baseline_sha256", "agent_sha256")}
                                   for item in group["files"]]
    if report["partial"] or issues:
        return output

    findings, seen = output["findings"], set()
    size = 0

    def emit(code, subject, path_a, a, path_b, b, edge=None):
        nonlocal size
        key = code, subject, path_a, path_b, edge and edge["source"]
        if key in seen:
            return
        seen.add(key)
        title, severity, explanation = RULES[code]
        finding = {"rule": code, "title": title, "severity": severity, "subject": subject,
                   "explanation": explanation, "agent_a": _evidence(path_a, a),
                   "agent_b": _evidence(path_b, b), "dependency": edge}
        data = json.dumps(finding, sort_keys=True).encode()
        size += len(data)
        if size > MAX_REPORT or len(findings) >= MAX_FINDINGS:
            raise AnalysisLimit("Finding limit exceeded.")
        finding["id"] = hashlib.sha256(data).hexdigest()[:20]
        findings.append(finding)

    changes, providers, references = {}, {}, {}
    for agent in AGENTS:
        changes[agent], providers[agent], references[agent] = {}, {}, []
        for path, item in files[agent].items():
            edits, symbols, edges = _index(item)
            changes[agent][path] = edits
            for name, row in symbols.items():
                providers[agent][name] = (path, row)
            for source, target, kind, line, row in edges:
                edge = {"agent": agent, "source": source, "target": target, "kind": kind, "line": line}
                size += len(json.dumps(edge))
                if len(output["edges"]) >= MAX_EDGES or size > MAX_REPORT:
                    raise AnalysisLimit("Dependency graph limit exceeded.")
                output["edges"].append(edge)
                references[agent].append((path, row, edge))

    left, right = (files[name] for name in AGENTS)
    for path in sorted(left.keys() & right.keys()):
        _compare_file(path, left[path], right[path], changes["agent_a"][path],
                      changes["agent_b"][path], emit)

    for consumer, producer in (AGENTS, AGENTS[::-1]):
        for path, row, edge in references[consumer]:
            target = edge["target"]
            if target not in providers[producer]:
                continue
            other_path, other = providers[producer][target]
            if other["change"] == "possible_rename":
                code = "C09"
            elif other["change"] == "deleted" or other["kind"] in ("signature", "class"):
                code = "C06"
            elif edge["kind"] == "ImportFrom":
                continue
            else:
                code = "C12"
            pair = [(path, row), (other_path, other)]
            if consumer == "agent_b":
                pair.reverse()
            emit(code, target, *pair[0], *pair[1], edge)
    findings.sort(key=lambda f: (("high", "medium", "low").index(f["severity"]),
                                 f["rule"], f["subject"], f["id"]))
    output["status"] = "review" if findings else "clear"
    output["severity_counts"] = dict(Counter(f["severity"] for f in findings))
    return output
